// What is asked of the buildings in a cell: what each kind of them got, made and holds, how satisfied
// that left it, and where what it made went (railroads.ui.hex_rows).
#include <algorithm>
#include <cmath>
#include <functional>
#include <map>
#include <optional>
#include <tuple>

#include "../building/building.hpp"
#include "../money/goods.hpp"
#include "../tables.hpp"
#include "../track_rules.hpp"
#include "../words.hpp"
#include "amounts.hpp"
#include "events.hpp"
#include "points.hpp"
#include "recipes.hpp"
#include "trade.hpp"

namespace rail {

namespace {

// How much of something came or went last month, of all that was wanted of it.
struct Flow {
    std::string what;
    double done = 0.0, wanted = 0.0;
    double weight = 0.0;  // how much it matters, of what they must get
    bool boost = false;   // of a bonus good, whether it makes them make more
};

// How last month went for the buildings of a kind in a cell: what came of what they must get and of what
// they can do without, and what went of what they make.
struct LastMonth {
    std::vector<Flow> must, bonus, gave;
};

const Flow* flow_of(const std::vector<Flow>& flows, const std::string& what) {
    const auto found = std::ranges::find(flows, what, &Flow::what);
    return found == flows.end() ? nullptr : &*found;
}

Dict told(const Flow& flow) { return {{"good", flow.what}, {"done", flow.done}, {"wanted", flow.wanted}}; }

// The goods a kind makes, as it makes them.
std::vector<Good> made_by(const Market& market, const Group& group) {
    std::vector<Good> found;
    for (const Recipe* recipe : recipe_chain(group.kind)) {
        found.push_back(recipe->makes);
        for (const auto& [good, share] : recipe->also) found.push_back(good);
    }
    if (found.empty())
        for (int i = group.makes.first; i < group.makes.last; ++i) found.push_back(market.makes[i].good);
    return found;
}

LastMonth last_month(const Market& market, const Group& group) {
    LastMonth last;
    std::vector<Flow> spared;
    const KindYear& rules = *group.rules;
    const auto take = [&](Need need) {
        const Want* want = market.want_of(group, need);
        if (want == nullptr || !want->asks || want->wanted <= EPSILON || !std::isfinite(want->wanted)) return;
        Flow flow{name_of(need), want->got, want->wanted, amount_of(rules.weights, need), find(rules.boosts, need) != nullptr};
        if (flow.boost || find(rules.bonus, need) != nullptr) {
            last.bonus.push_back(std::move(flow));
            return;
        }
        // A part of some needs is only a bonus, as a home's second half of its food.
        if (const double spare = amount_of(rules.parts, need) * group.count; spare > 0) {
            const double must = std::max(flow.wanted - spare, 0.0);
            const double over = flow.done - must > DUST * flow.wanted ? flow.done - must : 0.0;
            spared.push_back({flow.what, std::min(over, spare), spare});
            flow.done = std::min(flow.done, must);
            flow.wanted = must;
        }
        last.must.push_back(std::move(flow));
    };
    for (const Step& step : pipeline())
        if (const Need* need = std::get_if<Need>(&step)) take(*need);
    take(Need::WORK);
    last.bonus.insert(last.bonus.begin(), spared.begin(), spared.end());
    std::ranges::stable_sort(last.must, std::greater{}, &Flow::weight);
    for (const Good good : made_by(market, group))
        if (const Make* make = market.make_of(group, good); make != nullptr && group.traded && (make->could > EPSILON || make->most > EPSILON))
            last.gave.push_back({name_of(good), make->given, make->could});
    return last;
}

std::string mood_of(double share) {
    static const double HALF = table("trade", "HALF_SATISFIED").real();
    return name_of(share <= 0.0               ? Satisfaction::UNSATISFIED
                   : share < HALF             ? Satisfaction::SHORT
                   : share >= 1.0 - EPSILON ? Satisfaction::THRIVING
                                              : Satisfaction::CONTENT);
}

// How their satisfaction last month was worked out, in words.
std::string explained(const Market& market, const Group& group, const LastMonth& last) {
    if (is_miracle(group.kind)) return "MIRACLE: always 100%! Whatever it gets, it works its miracles and is satisfied.";
    if (!group.satisfaction) return "It neither needs nor makes anything now.";
    static const double A_BONUS = table("trade", "BONUS_PER_GOOD").real();
    double times = 1.0, could_make = 0.0;
    std::string lifts, text;
    for (const Flow& flow : last.bonus) {
        if (flow.boost || flow.done <= 0) continue;
        const double lift = A_BONUS * std::min(flow.done / flow.wanted, 1.0);
        lifts += (lifts.empty() ? "" : ", ") + flow.what + " +" + percent(lift);
        times += lift;
    }
    for (int i = group.makes.first; i < group.makes.last; ++i)
        if (!market.makes[i].other) could_make += market.makes[i].could;
    if (could_make > 0) {
        const std::string met = percent(*group.satisfaction / times);
        text = group.wanted - could_make > DUST * group.wanted ? "Of all it must get and could make, " + met + " came and went."
                                                               : "Of all it could make, " + met + " went to buyers.";
    } else {
        double met = 0.0, weights = 0.0;
        for (const Flow& flow : last.must) weights += flow.weight;
        for (const auto& [need, weight] : group.rules->weights) {
            const Flow* flow = flow_of(last.must, name_of(need));
            if (flow == nullptr) continue;
            if (need == Need::FOOD && hungers(group.kind) && flow->done <= 0)
                return "It got no food at all, so it is unsatisfied whatever else it got.";
            const double part = std::min(flow->done / flow->wanted, 1.0), share = weight / weights;
            text += (text.empty() ? "" : " + ") + flow->what + " " + percent(part) + " \u00d7 " + percent(share);
            met += part * share;
        }
        text = "Of what it must have, weighed by how much each matters, it got " + percent(met) + ": " + text + ".";
    }
    if (!lifts.empty()) text += " Times " + with_commas(times, 2) + " for its bonus goods (" + lifts + ").";
    return text + " Satisfied " + percent(*group.satisfaction) + ".";
}

// The kinds in a cell in the order the first of each went up, and how many of each.
std::vector<std::pair<BuildingKind, int>> kinds_at(const Constructions& built, Cell cell) {
    std::vector<std::pair<BuildingKind, int>> found;
    for (const Construction& one : built.at(cell)) {
        const auto* building = std::get_if<Building>(&one);
        if (building == nullptr) continue;
        const auto same = std::ranges::find(found, building->kind, &std::pair<BuildingKind, int>::first);
        if (same == found.end()) found.emplace_back(building->kind, 1);
        else ++same->second;
    }
    return found;
}

std::string land_name(const Ground& ground) {
    if (ground.terrain != Terrain::LAND) return capital(table("windows", "WATER_BIOMES")[name_of(ground.terrain)].text());
    if (ground.relief == Relief::MOUNTAINS) return ground.temperature == Temperature::COLD ? "Snow" : "Mountain";
    return capital(table("windows", "LAND_BIOMES")[name_of(ground.temperature) + "|" + name_of(ground.vegetation)].text());
}

// The points a cell's buildings give, and all within the neighbourhood of it.
List points_around(const Constructions& built, const Grid& grid, Cell cell) {
    static const int STEPS = static_cast<int>(table("growth", "NEIGHBOURHOOD_STEPS").integer());
    By<Points, int> here(0), nearby(0);
    for (const Near& near : grid.within(cell, STEPS))
        for (const auto& [kind, count] : kinds_at(built, near.cell))
            for (const auto& [points, value] : given_by(kind)) {
                nearby[points] += count * value;
                if (near.away == 0) here[points] += count * value;
            }
    List found;
    for (const Points points : all_of<Points>())
        if (nearby[points] != 0) found.push_back(Dict{{"name", name_of(points)}, {"here", here[points]}, {"nearby", nearby[points]}});
    return found;
}

// A cell as its window shows it.
class CellTold {
public:
    CellTold(const Game& game, Trade& trade, Cell cell)
        : game_(game), trade_(trade), boards_(game.module<Boards>()), market_(trade.economy().market()), cell_(cell) {}

    Dict value() const {
        const Ground ground = game_.land.ground(cell_);
        const std::string dot = "  \u00b7  ";
        return {{"cell", cell_},
                {"title", land_name(ground)},
                {"land", name_of(ground.relief) + dot + name_of(ground.vegetation) + dot + name_of(ground.temperature) + " climate" + dot +
                             std::to_string(ground.height_m) + " m"},
                {"points", points_around(game_.built, game_.land.grid(), cell_)},
                {"buildings", listed(kinds_at(game_.built, cell_), [&](const auto& one) { return buildings(one.first, one.second); })},
                {"others", others()},
                {"handed", handed()}};
    }

private:
    Dict buildings(BuildingKind kind, int count) const;
    List recipes(const Group& group, const LastMonth& last) const;
    List others() const;
    List handed() const;
    std::string takers(Cell cell, std::optional<Good> good) const;

    const Game& game_;
    Trade& trade_;
    const Boards& boards_;
    const Market& market_;
    Cell cell_;
};

Dict CellTold::buildings(BuildingKind kind, int count) const {
    const Group& group = *market_.find(kind, cell_);
    const KindYear& rules = *group.rules;
    const LastMonth last = last_month(market_, group);
    const bool known = group.traded && trades(kind);
    const double satisfied = group.satisfaction.value_or(1.0);
    double weights = 0.0;
    for (const auto& [need, weight] : rules.weights) weights += weight;

    List stock, makes, needs;
    const auto held = [&](Need need) {
        const Want* want = market_.want_of(group, need);
        stock.push_back(Dict{{"good", name_of(need)}, {"amount", want == nullptr ? 0.0 : want->stock}});
    };
    if (const Recipe* recipe = recipe_of(kind)) {
        for (const auto& [need, amount] : recipe->per_unit) held(need);
        for (const Recipe* other = recipe->other.get(); other != nullptr; other = other->other.get())
            for (const auto& [need, amount] : other->per_unit)
                if (find(recipe->per_unit, need) == nullptr) held(need);
    }
    for (const auto& [good, amount] : is_port(kind) ? trade_.ports().gives_at(cell_) : rules.makes) makes.push_back(name_of(good));
    const auto needed = [&](Need need, double amount) { needs.push_back(Dict{{"good", name_of(need)}, {"amount", amount * count}}); };
    for (const auto& [need, amount] : rules.demands) needed(need, amount - amount_of(rules.parts, need));
    if (is_port(kind))
        for (const auto& [need, amount] : trade_.ports().takes_at(cell_)) needed(need, amount);

    Value work;
    if (const double most = work_made(kind) * count; most > 0)
        work = told({name_of(Need::WORK), known ? std::min(satisfied, 1.0) * most : 0.0, most});
    return {{"kind", name_of(kind)},
            {"count", count},
            {"percent", known ? Value(satisfied) : Value()},
            {"mood", known ? mood_of(satisfied) : "-"},
            {"unsatisfied", known && satisfied <= 0.0},
            {"miracle", is_miracle(kind)},
            {"explained", known ? explained(market_, group, last) : ""},
            {"got", listed(last.must,
                           [&](const Flow& flow) {
                               Dict one = told(flow);
                               one.set("weight", flow.weight > 0 ? Value(flow.weight / weights) : Value());
                               return one;
                           })},
            {"gave", listed(last.gave, told)},
            {"bonus", listed(last.bonus, told)},
            {"stock", std::move(stock)},
            {"work", std::move(work)},
            {"makes", std::move(makes)},
            {"needs", std::move(needs)},
            {"recipes", recipes(group, last)},
            {"formulas", recipe_formulas(kind, trade_.kinds(), boards_, boards_.year())}};
}

// A works' recipes with what goes in and out of each in a month, and how that went last month.
List CellTold::recipes(const Group& group, const LastMonth& last) const {
    const int year = boards_.year();
    const auto part = [](const std::string& what, double amount, const Flow* flow, bool instead, double unsold, double held) {
        return Dict{{"good", what},
                    {"amount", amount},
                    {"done", flow == nullptr ? Value() : Value(flow->done)},
                    {"wanted", flow == nullptr ? Value() : Value(flow->wanted)},
                    {"instead", instead},
                    {"unsold", unsold},
                    {"held", held}};
    };
    const auto taken = [&](Need need, double amount, bool instead = false) {
        const std::string what = name_of(need);
        const Flow* flow = flow_of(last.must, what);
        const Want* want = market_.want_of(group, need);
        return part(what, amount, flow == nullptr ? flow_of(last.bonus, what) : flow, instead, 0.0, want == nullptr ? 0.0 : want->stock);
    };
    const auto given = [&](Good good, double amount) {
        const Make* make = market_.make_of(group, good);
        return part(name_of(good), amount, flow_of(last.gave, name_of(good)), false, make == nullptr ? 0.0 : make->left(), 0.0);
    };
    List found;
    for (const Recipe* recipe : recipe_chain(group.kind)) {
        const double most = recipe->most * group.count, made = most * boards_.of_year(year).make_factor(recipe->makes);
        const std::vector<Swap> swaps = trade_.kinds().swaps(group.kind, *recipe, year);
        List inputs, outputs, boosts;
        outputs.push_back(given(recipe->makes, made));
        for (const auto& [need, per_unit] : recipe->inputs(boards_, year)) {
            const double amount = most * per_unit * rise_of(boards_, group.kind, need, year);
            inputs.push_back(taken(need, amount));
            for (const Swap& swap : swaps)
                if (swap.instead_of == need) inputs.push_back(taken(swap.need, amount / swap.times, true));
        }
        for (const auto& [good, share] : recipe->also) outputs.push_back(given(good, made * share));
        for (const auto& [need, per_unit] : recipe->boosts)
            if (find(group.rules->boosts, need) != nullptr)
                boosts.push_back(taken(need, most * per_unit * rise_of(boards_, group.kind, need, year)));
        found.push_back(Dict{{"inputs", std::move(inputs)}, {"outputs", std::move(outputs)}, {"boosts", std::move(boosts)}});
    }
    return found;
}

// What stands here besides buildings, a line each, and what of the buildings is the player's.
List CellTold::others() const {
    Stations& stations = game_.module<Works>().stations();
    List lines;
    for (const Construction& one : game_.built.at(cell_)) {
        if (const auto* station = std::get_if<Station>(&one)) {
            lines.push_back("station: " + stations.name(station->cell));
        } else if (const auto* annex = std::get_if<Annex>(&one)) {
            lines.push_back(name_of(annex->facility) + " of " + stations.name(annex->station));
        } else if (const auto* track = std::get_if<Track>(&one)) {
            lines.push_back("track (" + name_of(track->width) + ", " + bed_name(track->bed, track->bridge, game_.built.is_flyover(*track)) +
                            (track->maglev ? ", maglev" : track->electric ? ", electric" : "") + ")");
        }
    }
    const Owners& owners = trade_.owners();
    std::string owned;
    bool any_controlled = false;
    for (const auto& [kind, count] : kinds_at(game_.built, cell_)) {
        const Ledger::Place place = {kind, cell_};
        const int shares = owners.owned(place);
        if (shares == 0) continue;
        any_controlled |= owners.controls(place);
        owned += (owned.empty() ? "" : ", ") + with_commas(shares) + " shares of the " + (count == 1 ? name_of(kind) : several(name_of(kind))) +
                 (owners.controls(place) ? ", which you control" : "");
    }
    if (!owned.empty())
        lines.push_back(owners.company() + " owns here: " + owned + "." + (any_controlled ? " A gold dollar hangs over what it controls." : ""));
    return lines;
}

// Where what the buildings here made went last month, the most first.
List CellTold::handed() const {
    struct Row {
        std::optional<Good> good;
        int to = 0;
        bool station = false;
        double amount = 0.0;
    };
    const Grid& grid = game_.land.grid();
    const int from = grid.flat(cell_);
    std::map<std::tuple<int, bool, int>, Row> sums;
    const HandOuts& went = trade_.economy().went();
    for (const auto& [sent, station] : {std::pair(&went.to_cells, false), std::pair(&went.to_stations, true)})
        for (const Sent& one : *sent) {
            if (one.from != from) continue;
            Row& row = sums[{one.good ? static_cast<int>(*one.good) : count_of<Good>, station, one.to}];
            row = {one.good, one.to, station, row.amount + one.amount};
        }
    std::vector<Row> rows;
    for (const auto& [key, row] : sums)
        if (row.amount > EPSILON) rows.push_back(row);
    std::ranges::stable_sort(rows, std::greater{}, &Row::amount);
    return listed(rows, [&](const Row& row) {
        const Cell to = grid.cell(row.to);
        return Dict{{"good", row.good ? name_of(*row.good) : name_of(Need::WORK)},
                    {"to", row.station ? "station " + game_.module<Works>().stations().name(to) : takers(to, row.good)},
                    {"amount", row.amount}};
    });
}

// The buildings in a cell that take a good, and where they stand.
std::string CellTold::takers(Cell cell, std::optional<Good> good) const {
    std::string names;
    for (const auto& [kind, count] : kinds_at(game_.built, cell))
        if (market_.takes(*market_.find(kind, cell), good)) names += (names.empty() ? "" : ", ") + times_over(name_of(kind), count);
    return (names.empty() ? "buildings" : names) + " at " + std::to_string(cell.row) + ", " + std::to_string(cell.col);
}

}  // namespace

void Trade::enter_works(Api& api) {
    api.question("cell", [this](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        return game_.land.grid().contains(cell) ? Value(CellTold(game_, *this, cell).value()) : Value();
    });
    api.question("note_works", [this](const Args&) -> Value {
        const Market& market = economy_.market();
        Dict found;
        for (const Group& group : market.groups) {
            if (!group.traded) continue;
            Dict one, got, gave, stock;
            for (int i = group.wants.first; i < group.wants.last; ++i) {
                const Want& want = market.wants[i];
                if (want.asks && (want.got != 0.0 || want.wanted != 0.0)) got.set(name_of(want.need), List{want.got, want.wanted});
                if (want.stock != 0.0) stock.set(name_of(want.need), want.stock);
            }
            for (int i = group.makes.first; i < group.makes.last; ++i) {
                const Make& make = market.makes[i];
                const double left = std::max(make.offered - make.given, 0.0);
                if (make.given != 0.0 || left != 0.0) gave.set(name_of(make.good), List{make.given, left});
            }
            one.set("satisfied", group.satisfaction ? Value(*group.satisfaction) : Value());
            for (auto [name, amounts] : {std::pair("got", &got), std::pair("gave", &gave), std::pair("stock", &stock)})
                if (!amounts->empty()) one.set(name, std::move(*amounts));
            found.set(name_of(group.kind) + "|" + std::to_string(group.cell.row) + "|" + std::to_string(group.cell.col), std::move(one));
        }
        return found;
    });
}

}  // namespace rail
