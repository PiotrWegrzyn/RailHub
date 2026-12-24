// How likely every line's first kind of building is to come up within a year, in each cell and on the whole map,
// and why not where it can't (railroads.sim.growth_odds), for the growth window, its lens and a cell's details.
//
// A cell's chance in a month is its chance of a turn on the line, none where the line's caps leave no room for one
// more, and none anywhere while the line has not opened, the map holds as many as it may or nothing on it makes
// the main inputs. How many the map gets a year is the sum of every cell's chances: the most to expect, as one that
// comes up may merge with others of its kind, or find no room.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <functional>
#include <ranges>

#include "../money/boards.hpp"
#include "../tables.hpp"
#include "../trade/events.hpp"
#include "../words.hpp"
#include "growth.hpp"

namespace rail {

namespace {

constexpr int YEAR = 12;

using Reasons = std::vector<std::string>;

std::size_t at(int flat) { return static_cast<std::size_t>(flat); }

std::string a(const std::string& name) {
    return (std::string_view("aeiou").find(name[0]) == std::string_view::npos ? "a " : "an ") + name;
}

// So many points nearby, in words: for people a level of town.
std::string town_needed(Points points, int needed) {
    if (points == Points::POPULATION)
        for (const TownLevel level : all_of<TownLevel>()) {
            if (static_cast<int>(level) != needed) continue;
            std::string town = name_of(level);
            std::ranges::replace(town, '_', ' ');
            return "a " + town + " (" + std::to_string(needed) + " population points nearby)";
        }
    return std::to_string(needed) + " " + name_of(points) + " points nearby";
}

const Line& line_from(BuildingKind first) {
    const auto found = std::ranges::find(lines(), first, &Line::first);
    if (found == lines().end()) throw Wrong("No line of buildings begins with a " + name_of(first));
    return *found;
}

double yearly(double monthly) { return 1.0 - std::pow(1.0 - monthly, YEAR); }

int standing_nearby(const Growth& growth, BuildingKind kind, int flat) {
    int found = 0;
    for (const int near : growth.census().around(flat)) found += growth.census().in(near, kind);
    return found;
}

// Why none of the line's first kind can come up anywhere on the map, whatever the land.
Reasons map_reasons(const Game& game, const Line& line) {
    static const auto MOST_NAMED = at(static_cast<int>(table("growth_odds", "MOST_MAKERS_NAMED").integer()));
    const Growth& growth = game.module<Growth>();
    const Boards& boards = game.module<Boards>();
    const BuildingKind first = line.first();
    const int year = growth.year(), era = kind_era(first);
    Reasons found;
    if (line.from_year > year) found.push_back("Grows from " + std::to_string(line.from_year) + ".");
    if (!boards.era_come(era, year)) found.push_back("Comes with era " + std::to_string(era) + ".");
    if (!boards.kind_opened(first, year)) {
        const Value& opened = table("tiles", "KIND_OPENED_BY")[name_of(first)];
        found.push_back("Comes once " + opened[0].text() + " demand is at level " + std::to_string(opened[1].integer()) + ".");
    }
    if (!growth.is_open(line)) return found;
    for (const std::vector<BuildingKind>& makers : growth.inputs_of(first)) {
        if (std::ranges::any_of(makers, [&](BuildingKind maker) { return growth.census().standing(maker) > 0; })) continue;
        Reasons names;
        for (const BuildingKind maker : makers) names.push_back(name_of(maker));
        std::ranges::sort(names);
        names.resize(std::min(names.size(), MOST_NAMED));
        found.push_back("Needs " + a(either(names)) + " somewhere on the map.");
    }
    if (line.land_cells_each && growth.as_many_as_first(line) >= growth.land_cells() / *line.land_cells_each)
        found.push_back("The map holds one for every " + with_commas(*line.land_cells_each) + " land cells at most, and has as many.");
    return found;
}

// Why the line's land weighs nothing in a cell: each of its rules that by itself rules the cell out.
Reasons land_reasons(const Land& land, const Line& line, Cell cell) {
    if (land.is_locked(cell)) return {"This land is not bought yet."};
    const Ground own = land.ground(cell);
    if (own.terrain != Terrain::LAND) return {"Nothing grows on the water."};
    static const LandRules BARE = [] {
        LandRules bare;
        bare.vegetation.fill(1.0);
        bare.relief.fill(1.0);
        bare.temperature.fill(1.0);
        bare.water.fill(1.0);
        return bare;
    }();
    const LandRules& rules = line.land();
    Reasons found;
    const auto alone = [&](auto LandRules::*rule, auto why) {
        LandRules one = BARE;
        one.*rule = rules.*rule;
        if (weigh(one, land, cell) <= 0) found.push_back(why());
    };
    alone(&LandRules::vegetation, [&] { return "Not on " + name_of(own.vegetation) + "."; });
    alone(&LandRules::relief, [&] {
        return own.relief == Relief::FLAT ? "Not on flat land." : "Not in " + name_of(own.relief) + ".";
    });
    alone(&LandRules::temperature, [&] { return "Not in a " + name_of(own.temperature) + " climate."; });
    alone(&LandRules::water, [&]() -> std::string {
        Reasons waters;
        for (const auto& [name, weight] : table("ladders", "LADDERS")[line.number]["land"]["water"].dict())
            if (const Value* called = table("growth_odds", "WATERS").find(name); called != nullptr && weight.real() > 0)
                waters.push_back(called->text());
        return waters.empty() ? "Not beside this water." : "Only beside " + either(waters) + ".";
    });
    alone(&LandRules::beside_mountains, [] { return "Not beside mountains."; });
    alone(&LandRules::forest_edge, [] { return "Only where a forest meets open flat land."; });
    alone(&LandRules::least_forest_nearby, [&] {
        int forests = own.vegetation == Vegetation::FOREST;
        for (const Cell near : land.grid().neighbours(cell)) {
            const Ground beside = land.ground(near);
            forests += beside.terrain == Terrain::LAND && beside.vegetation == Vegetation::FOREST;
        }
        return "Needs " + std::to_string(rules.least_forest_nearby) + " forest cells around; there are " + std::to_string(forests) + ".";
    });
    alone(&LandRules::forest_share, [] { return "Only among forest."; });
    alone(&LandRules::inland_plain, [] { return "Not on flat land away from the sea and lakes."; });
    alone(&LandRules::most_latitude, [&] {
        char degrees[32];
        std::snprintf(degrees, sizeof degrees, "%g", *rules.most_latitude);
        return "Only within " + std::string(degrees) + "° of the equator.";
    });
    alone(&LandRules::region, [] { return "Only in its own part of the world."; });
    return found.empty() ? Reasons{"The land here does not suit it."} : found;
}

// Every reason one more of the line's first kind can't come up in a cell; none if it can.
Reasons why_not_here(const Game& game, const Line& line, Cell cell) {
    const Growth& growth = game.module<Growth>();
    const Census& census = growth.census();
    const int flat = growth.grid().flat(cell);
    Reasons found = map_reasons(game, line);
    if (growth.odds().land(line, flat) <= 0) std::ranges::move(land_reasons(growth.land(), line, cell), std::back_inserter(found));
    for (const auto& [points, needed] : line.needs)
        if (const int have = census.nearby(points, flat); have < needed)
            found.push_back("Needs " + town_needed(points, needed) + "; there are " + std::to_string(have) + ".");
    if (const int people = census.nearby(Points::POPULATION, flat); line.crowded_at && people >= *line.crowded_at)
        found.push_back("Too many people nearby: " + std::to_string(people) + " population points, it grows only under " +
                        std::to_string(*line.crowded_at) + ".");
    int here = 0;
    for (const BuildingKind kind : line.kinds)
        if (line.one_per_cell || kind == line.first()) here += census.in(flat, kind);
    if (line.most_per_cell && here >= *line.most_per_cell)
        found.push_back(std::to_string(here) + " stand here already, the most a cell holds.");
    if (const int nearby = standing_nearby(growth, line.first(), flat); line.most_nearby && nearby >= *line.most_nearby)
        found.push_back(std::to_string(nearby) + " stand nearby already, the most a neighbourhood holds.");
    if (line.apart && std::ranges::any_of(growth.grid().within(cell, *line.apart), [&](const Near& near) {
            return std::ranges::any_of(line.kinds, [&](BuildingKind kind) { return census.in(near.cell, kind) > 0; });
        }))
        found.push_back("Another stands within " + std::to_string(*line.apart) + " cells.");
    return found;
}

// The first reason none of the line's first kind can come up anywhere.
std::string why_none(const Game& game, const Line& line) {
    if (const Reasons reasons = map_reasons(game, line); !reasons.empty()) return reasons[0];
    const Growth& growth = game.module<Growth>();
    std::vector<int> suits;
    for (const int flat : growth.odds().cells(line))
        if (growth.odds().land(line, flat) > 0) suits.push_back(flat);
    if (suits.empty()) return "No land on this map suits it.";
    std::vector<int> met = suits;
    for (const auto& [points, needed] : line.needs) {
        const auto lacks = [&](int flat) { return growth.census().nearby(points, flat) < needed; };
        if (std::ranges::all_of(suits, lacks)) return "Needs " + town_needed(points, needed) + ", and no land that suits it has them.";
        std::erase_if(met, lacks);
    }
    if (met.empty()) return "No land that suits it has all it needs nearby.";
    if (line.crowded_at && std::ranges::none_of(met, [&](int flat) { return growth.census().nearby(Points::POPULATION, flat) < *line.crowded_at; }))
        return "Too many people live everywhere it could grow.";
    return "Everywhere it could grow is full, or too close to another.";
}

// The other ways a line's buildings come up: merges of another line's into its first kind, the map's least, and
// merges and rises up it.
Reasons other_ways(const Growth& growth, const Line& line) {
    Reasons found;
    const auto gathered = [](BuildingKind small, const Merge& merge) {
        return times_over(name_of(small), merge.needed) + " in a neighbourhood merge into ";
    };
    for (const Line& other : lines())
        for (const auto& [small, merge] : other.merges)
            if (merge.into == line.first()) found.push_back(gathered(small, merge) + "one.");
    if (const int least = growth.least_of(line); least > 0 && (!growth.rule.top_ups || growth.rule.top_ups->contains(line.first())))
        found.push_back("The map keeps at least " + std::to_string(least) + ": one more a year, drawn by these chances.");
    for (const BuildingKind small : line.kinds)
        if (const auto merge = line.merges.find(small); merge != line.merges.end())
            found.push_back(gathered(small, merge->second) + a(name_of(merge->second.into)) + ".");
    for (const BuildingKind small : line.kinds)
        if (const auto rise = line.rises.find(small); rise != line.rises.end())
            found.push_back(capital(a(name_of(small))) + " becomes " + a(name_of(rise->second.into)) + " with " +
                            std::to_string(rise->second.people) + " population points nearby" +
                            (rise->second.only_one ? ", the first to get there only" : "") + ".");
    return found;
}

// What one more of the line's first kind coming up in a cell makes with those around it, if anything.
Value one_more_makes(const Growth& growth, const Line& line, int flat) {
    const auto merge = line.merges.find(line.first());
    if (merge == line.merges.end() || 1 + standing_nearby(growth, line.first(), flat) < merge->second.needed) return {};
    return "One more here merges " + times_over(name_of(line.first()), merge->second.pulled_down) + " into " +
           a(name_of(merge->second.into)) + ".";
}

double faster(const Growth& growth, const Line& line) {
    return line.has(BuildingKind::OUTPOST) ? military_growth(growth.year()) : 1.0;
}

// The cells the line's own caps leave no room in for one more of its first kind.
std::vector<char> full_cells(const Growth& growth, const Line& line) {
    const Census& census = growth.census();
    const Grid& grid = growth.grid();
    std::vector<char> full(at(grid.count()), false);
    if (!line.most_per_cell && !line.most_nearby && !line.apart) return full;
    std::vector<int> nearby(line.most_nearby ? full.size() : 0, 0), held(line.most_per_cell ? full.size() : 0, 0);
    for (const BuildingKind kind : line.kinds) {
        if (census.standing(kind) == 0) continue;
        const bool first = kind == line.first();
        for (const int flat : census.cells_with(kind)) {
            const int many = census.in(flat, kind);
            if (line.most_per_cell && (first || line.one_per_cell)) full[at(flat)] |= (held[at(flat)] += many) >= *line.most_per_cell;
            if (line.most_nearby && first)
                for (const int near : census.around(flat)) full[at(near)] |= (nearby[at(near)] += many) >= *line.most_nearby;
            if (line.apart)
                for (const Near& near : grid.within(grid.cell(flat), *line.apart)) full[at(grid.flat(near.cell))] = true;
        }
    }
    return full;
}

// Goes through the cells whose land suits the line, each with the chance of one more of its first kind coming up there
// this month: visit(flat, chance).
template <class Visit>
void go_through(const Game& game, const Line& line, Visit visit) {
    const Growth& growth = game.module<Growth>();
    const Odds& odds = growth.odds();
    const bool none = !map_reasons(game, line).empty(), owned = !growth.owner_factors(line).empty();
    const std::vector<char> full = full_cells(growth, line);
    const double times = faster(growth, line);
    for (const int flat : odds.cells(line)) {
        if (odds.land(line, flat) <= 0) continue;
        double chance = 0.0;
        if (!none && !full[at(flat)]) chance = owned ? growth.chance(line, flat) : growth.meets_needs(line, flat) ? odds.chance(line, flat) : 0.0;
        visit(flat, std::min(chance * times, 1.0));
    }
}

// The same of one cell.
double monthly_chance(const Game& game, const Line& line, Cell cell) {
    const Growth& growth = game.module<Growth>();
    if (!map_reasons(game, line).empty() || !growth.allows(line, cell)) return 0.0;
    return std::min(growth.chance(line, growth.grid().flat(cell)) * faster(growth, line), 1.0);
}

Dict told(const Game& game, const Line& line) {
    const Growth& growth = game.module<Growth>();
    double sum = 0.0, highest = 0.0;
    int best = 0, standing = 0;
    go_through(game, line, [&](int flat, double chance) {
        sum += chance;
        if (chance > highest) {
            highest = chance;
            best = flat;
        }
    });
    for (const BuildingKind kind : line.kinds) standing += growth.census().standing(kind);
    return Dict{{"kind", name_of(line.first())},
                {"standing", standing},
                {"per_year", sum * YEAR},
                {"best", sum > 0 ? Value(growth.grid().cell(best)) : Value()},
                {"why_none", sum > 0 ? Value() : Value(why_none(game, line))},
                {"other_ways", listed(other_ways(growth, line), std::identity())}};
}

}  // namespace

void Growth::enter_odds(Api& api) {
    // Every line, or `many` of them `from` one on.
    api.question("growth", [this](const Args& args) -> Value {
        follow();
        List one_offs;
        if (novelties_.any())
            for (const auto& [kind, chance, when, why] : novelties_.odds(*this))
                one_offs.push_back(Dict{{"kind", name_of(kind)}, {"chance", chance}, {"when", when}, {"why_none", why ? Value(*why) : Value()}});
        const auto wanted = lines() | std::views::drop(args.integer("from", 0)) | std::views::take(args.integer("many", static_cast<int>(lines().size())));
        return Dict{{"lines", listed(wanted, [this](const Line& line) { return told(game_, line); })}, {"one_offs", std::move(one_offs)}};
    });
    api.question("growth_lens", [this](const Args& args) -> Value {
        follow();
        List cells, missing;
        Floats likely;
        double top = 0.0;
        go_through(game_, line_from(named<BuildingKind>(args.text("kind"))), [&](int flat, double monthly) {
            const double chance = yearly(monthly);
            (chance > 0 ? cells : missing).push_back(grid().cell(flat));
            if (chance > 0) likely.push_back(static_cast<float>(chance));
            top = std::max(top, chance);
        });
        return Dict{{"cells", std::move(cells)}, {"chances", std::move(likely)}, {"top", top}, {"missing", std::move(missing)}};
    });
    api.question("growth_here", [this](const Args& args) -> Value {
        follow();
        const Cell cell = args.cell("cell");
        const int flat = grid().flat(cell);
        Value picked, home;
        if (args.has("kind")) {
            const Line& line = line_from(named<BuildingKind>(args.text("kind")));
            const double chance = yearly(monthly_chance(game_, line, cell));
            picked = Dict{{"kind", name_of(line.first())},
                          {"chance", chance},
                          {"reasons", chance > 0 ? List() : listed(why_not_here(game_, line, cell), std::identity())},
                          {"one_more", one_more_makes(*this, line, flat)}};
        }
        std::vector<std::pair<double, const Line*>> likely;
        std::vector<const Line*> blocked;
        for (const Line& line : lines()) {
            const double chance = yearly(monthly_chance(game_, line, cell));
            const bool suits = odds_.land(line, flat) > 0;
            if (line.first() == BuildingKind::HOUSE && suits) home = chance;
            if (chance > 0) likely.emplace_back(chance, &line);
            else if (suits) blocked.push_back(&line);
        }
        std::ranges::stable_sort(likely, std::greater{}, &std::pair<double, const Line*>::first);
        std::ranges::sort(blocked, {}, [this](const Line* line) { return std::pair(!is_open(*line), name_of(line->first())); });
        return Dict{{"picked", std::move(picked)},
                    {"likeliest", listed(likely, [](const auto& one) { return Dict{{"kind", name_of(one.second->first())}, {"chance", one.first}}; })},
                    {"blocked", listed(blocked, [&](const Line* line) {
                         const Reasons reasons = why_not_here(game_, *line, cell);
                         return Dict{{"kind", name_of(line->first())}, {"why", reasons.empty() ? "" : reasons[0]}};
                     })},
                    {"home", std::move(home)}};
    });
}

}  // namespace rail
