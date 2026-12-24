#include "growth.hpp"

#include <algorithm>
#include <cmath>

#include "../building/building.hpp"
#include "../money/boards.hpp"
#include "../tables.hpp"
#include "../trade/events.hpp"
#include "../trade/points.hpp"
#include "../trade/trade.hpp"

namespace rail {

namespace {

// Above this chance a line draws for every cell instead of for as many as the highest chance would hit.
double thinning_up_to() {
    static const double CHANCE = table("growth", "THINNING_UP_TO").real();
    return CHANCE;
}

}  // namespace

Growth::Growth(Game& game)
    : game_(game), land_(game.land), built_(game.built), census_(game.land), odds_(game.land, census_),
      room_(game.built, game.land, game.module<Works>().shares()), luck_(0u) {}

Value Growth::begun(const Luck& luck, const Value& novelties, const std::set<Cell>& garrisons) {
    return Dict{{"luck", luck.value()},
                {"odds", Dict{{"served", Dict()}, {"shut", Dict()}, {"highest", Dict()}}},
                {"starving", List()},
                {"died_out", 0},
                {"ordered_year", Value()},
                {"known", List()},
                {"ordering", List()},
                {"novelties", novelties},
                {"gun_factories", List()},
                {"garrisons", listed(garrisons, [](Cell cell) { return cell; })}};
}

void Growth::load(const Dict& start) {
    for (int flat = 0; flat < grid().count(); ++flat) land_cells_ += land_.terrain_at(grid().cell(flat)) == Terrain::LAND;
    count_all();
    odds_.begin();
    const Value* read = start.find("growth");
    if (read == nullptr) return;
    grows_ = true;
    luck_ = Luck((*read)["luck"]);
    odds_.load((*read)["odds"]);
    for (const Value& one : (*read)["starving"].list())
        starving_[named<BuildingKind>(one[0].text())][grid().flat(one[1].cell())] = {static_cast<int>(one[2].integer()),
                                                                                     static_cast<int>(one[3].integer())};
    died_out_ = static_cast<int>((*read)["died_out"].integer());
    if (const Value* year = read->find("ordered_year")) ordered_year_ = static_cast<int>(year->integer());
    for (const Value& one : (*read)["known"].list()) known_.insert(named<BuildingKind>(one.text()));
    for (const Value& one : (*read)["ordering"].list()) ordering_.insert(named<GoodsTile>(one.text()));
    novelties_.load((*read)["novelties"]);
    for (const Value& one : (*read)["gun_factories"].list()) gun_factories_.push_back(one.cell());
    if (const Value* ground = read->find("garrisons"))
        for (const Value& one : ground->list()) garrisons_.insert(one.cell());
}

void Growth::save(Dict& start) const {
    if (!grows_) return;
    follow();
    List starving;
    for (const BuildingKind kind : all_of<BuildingKind>())
        for (const auto& [flat, starved] : starving_[kind])
            starving.push_back(List{name_of(kind), grid().cell(flat), starved.months, starved.fewest});
    const auto as_it_is = [](Cell cell) { return cell; };
    start.set("growth", Dict{{"luck", luck_.value()},
                              {"odds", odds_.value()},
                              {"starving", std::move(starving)},
                              {"died_out", died_out_},
                              {"ordered_year", ordered_year_ ? Value(*ordered_year_) : Value()},
                              {"known", listed(known_, name_of<BuildingKind>)},
                              {"ordering", listed(ordering_, name_of<GoodsTile>)},
                              {"novelties", novelties_.value()},
                              {"gun_factories", listed(gun_factories_, as_it_is)},
                              {"garrisons", listed(garrisons_, as_it_is)}});
}

// Every cell in what was saved has moved; on a bigger map the highest chances are looked for anew.
void Growth::moved(Dict& saved, const Move&) const {
    if (!grows_) return;
    Dict& odds = saved["growth"].dict()["odds"].dict();
    odds.set("highest", Dict());
    odds.set("shut", Dict());
}

void Growth::enter(Api& api) {
    enter_odds(api);
    enter_changes(api);
    api.question("note_growth", [this](const Args&) -> Value {
        Dict found;
        save(found);
        return found["growth"];
    });
    api.question("note_odds", [this](const Args& args) -> Value {
        follow();
        const Line& line = *line_of(named<BuildingKind>(args.text("line")));
        List land, chances, coming_up, turn;
        for (int flat = 0; flat < grid().count(); ++flat) {
            land.push_back(odds_.land(line, flat));
            chances.push_back(odds_.chance(line, flat));
            coming_up.push_back(odds_.coming_up(line, flat));
            turn.push_back(chance(line, flat));
        }
        return Dict{{"land", std::move(land)}, {"chance", std::move(chances)}, {"coming_up", std::move(coming_up)}, {"turn", std::move(turn)}};
    });
    api.question("note_standing", [this](const Args&) -> Value {
        follow();
        Dict cells, kinds;
        List forests;
        for (const Cell cell : built_.cells()) {
            List here;
            for (const Building& one : built_.buildings_at(cell)) here.push_back(name_of(one.kind));
            if (!here.empty()) cells.set(std::to_string(cell.row) + "|" + std::to_string(cell.col), std::move(here));
        }
        for (const BuildingKind kind : all_of<BuildingKind>())
            if (census_.standing(kind) > 0) kinds.set(name_of(kind), census_.standing(kind));
        for (int flat = 0; flat < grid().count(); ++flat)
            if (land_.vegetation[static_cast<std::size_t>(flat)] == static_cast<int>(Vegetation::FOREST)) forests.push_back(flat);
        return Dict{{"cells", std::move(cells)}, {"kinds", std::move(kinds)}, {"forests", std::move(forests)}};
    });
}

int Growth::year() const { return game_.module<Boards>().year(); }

const Census& Growth::census() const {
    follow();
    return census_;
}

const Odds& Growth::odds() const {
    follow();
    return odds_;
}

void Growth::count_all() {
    census_.clear();
    for (const Cell cell : built_.cells())
        for (const Building& one : built_.buildings_at(cell)) census_.add(grid().flat(cell), one.kind, 1);
    version_ = built_.version();
}

// Counts what went up and came down since it last did, one after another as the chances rise with each.
void Growth::follow() const {
    if (version_ == built_.version()) return;
    auto& self = const_cast<Growth&>(*this);
    const auto changes = built_.changes_since(version_);
    version_ = built_.version();
    if (changes) {
        for (const auto& [version, cell, kind, many] : *changes)
            if (kind) self.changed(grid().flat(cell), *kind, many);
        return;
    }
    self.count_all();
    self.odds_.begin();
    for (const BuildingKind kind : all_of<BuildingKind>())
        std::erase_if(starving_[kind], [&](const auto& one) { return census_.in(one.first, kind) == 0; });
}

void Growth::changed(int flat, BuildingKind kind, int many) {
    census_.add(flat, kind, many);
    odds_.built(flat, kind, many);
    if (census_.in(flat, kind) == 0) starving_[kind].erase(flat);
    if (!noting_) return;
    const Building what = {grid().cell(flat), kind};
    const auto [at, fresh] = noted_.try_emplace({what.cell, kind}, changes_.size());
    if (fresh) changes_.emplace_back(what, 0);
    changes_[at->second].second += many;
}

void Growth::build(const Building& building) {
    built_.build(building);
    follow();
}

int Growth::take_down(const Building& building) {
    const int owned = game_.module<Works>().shares().lose(building.cell, building.kind, 1);
    built_.remove(building);
    follow();
    return owned;
}

bool Growth::is_open(const Line& line) const {
    const Boards& boards = game_.module<Boards>();
    return line.from_year <= year() && boards.era_come(kind_era(line.first()), year()) && boards.kind_opened(line.first(), year());
}

const std::vector<std::vector<BuildingKind>>& Growth::inputs_of(BuildingKind kind) const {
    if (inputs_year_ != year()) {
        inputs_year_ = year();
        inputs_ = {};
    }
    auto& known = inputs_[kind];
    if (known) return *known;
    known.emplace();
    const Recipe* recipe = recipe_of(kind);
    if (recipe == nullptr) return *known;
    const Kinds& kinds = game_.module<Trade>().kinds();
    const std::vector<Swap> swaps = kinds.swaps(kind, *recipe, year());
    for (const auto& [need, amount] : recipe->inputs(game_.module<Boards>(), year())) {
        std::vector<Good> goods = rail::fits(need);
        for (const Swap& swap : swaps)
            if (swap.instead_of == need) goods.insert(goods.end(), rail::fits(swap.need).begin(), rail::fits(swap.need).end());
        std::vector<BuildingKind>& makers = known->emplace_back();
        for (const BuildingKind maker : all_of<BuildingKind>())
            if (std::ranges::any_of(kinds.of(maker, year()).makes, [&](const auto& one) { return std::ranges::find(goods, one.first) != goods.end(); }))
                makers.push_back(maker);
    }
    return *known;
}

bool Growth::stands(BuildingKind kind) const {
    if (stood_month_ != game_.months()) {
        stood_month_ = game_.months();
        stood_ = {};
    }
    if (!stood_[kind]) stood_[kind] = census_.standing(kind) > 0;
    return *stood_[kind];
}

bool Growth::has_inputs(const Line& line) const {
    return std::ranges::all_of(inputs_of(line.first()), [&](const auto& makers) {
        return std::ranges::any_of(makers, [&](BuildingKind maker) { return stands(maker); });
    });
}

int Growth::as_many_as_first(const Line& line) const {
    int stands_for = 1, total = 0;
    for (const BuildingKind kind : line.kinds) {
        total += stands_for * census_.standing(kind);
        const auto merge = line.merges.find(kind);
        stands_for *= merge == line.merges.end() ? 1 : merge->second.pulled_down;
    }
    return total;
}

bool Growth::meets_needs(const Line& line, int flat) const {
    for (const auto& [points, needed] : line.needs)
        if (census_.nearby(points, flat) < needed) return false;
    return !line.crowded_at || census_.nearby(Points::POPULATION, flat) < *line.crowded_at;
}

bool Growth::allows(const Line& line, Cell cell) const {
    if (line.most_per_cell) {
        int held = 0;
        for (const BuildingKind kind : line.kinds)
            if (line.one_per_cell || kind == line.first()) held += census_.in(cell, kind);
        if (held >= *line.most_per_cell) return false;
    }
    return allows_around(line, cell);
}

bool Growth::allows_around(const Line& line, Cell cell) const {
    const int flat = grid().flat(cell);
    if (line.crowded_at && census_.nearby(Points::POPULATION, flat) >= *line.crowded_at) return false;
    if (line.most_nearby) {
        int near = 0;
        for (const int one : census_.around(flat)) near += census_.in(one, line.first());
        if (near >= *line.most_nearby) return false;
    }
    if (!line.apart) return true;
    if (std::ranges::none_of(line.kinds, [&](BuildingKind kind) { return census_.standing(kind) > 0; })) return true;
    for (const Near& near : grid().within(cell, *line.apart))
        for (const BuildingKind kind : line.kinds)
            if (census_.in(near.cell, kind) > 0) return false;
    return true;
}

bool Growth::fits(const Line& line, Cell cell, std::optional<BuildingKind> kind) const {
    return allows(line, cell) && !built_.why_not(Building{cell, kind.value_or(line.first())});
}

Growth::OwnerFactors Growth::owner_factors(const Line& line) const {
    OwnerFactors found;
    for (const auto& [kind, cell] : game_.module<Works>().shares().places())
        if (line.has(kind)) found[grid().flat(cell)] = owner_factor(line, grid().flat(cell));
    return found;
}

double Growth::owner_factor(const Line& line, int flat) const {
    static const double MORE = table("ownership", "OWNED_CHANCE").real();
    const Shares& shares = game_.module<Works>().shares();
    double owned = 0.0;
    int standing = 0;
    for (const BuildingKind kind : line.kinds) {
        owned += static_cast<double>(shares.of(grid().cell(flat), kind)) / Shares::in_one();
        standing += census_.in(flat, kind);
    }
    return 1.0 + MORE * std::min(owned / std::max(standing, 1), 1.0);
}

double Growth::chance(const Line& line, int flat) const {
    if (!meets_needs(line, flat)) return 0.0;
    const double found = odds_.chance(line, flat);
    return found > 0 ? found * owner_factor(line, flat) : found;
}

void Growth::begins(const Turn&) {
    if (!grows_) return;
    follow();
    noting_ = true;
    changes_.clear();
    noted_.clear();
    disbanded_ = 0;
    crowd_out();
}

void Growth::month(const Turn& turn) {
    if (!grows_) return game_.module<Trade>().lead_pilgrims(turn);
    live_on_trade();
    if (turn.new_year()) {
        novelties_.year(*this);
        build_power_plants();
        order();
        top_up();
    }
    if (rule.history) happen(turn);
    change_forests(1);
    grow(1);
    noting_ = false;
}

// What the month's trade does to the buildings: those starving on end go, those with enough people around rise, and
// the satisfied ones breed.
void Growth::live_on_trade() {
    const std::vector<Traded> month = traded();
    die_out(month);
    raise_buildings();
    count_served(month);
}

// Each line draws the cells that take a turn on it, and then the turns are taken in any order.
void Growth::grow(int months) {
    std::vector<const Line*> growing, thin;
    for (const Line& line : lines())
        if (is_open(line) && !odds_.cells(line).empty() && odds_.highest(line) > 0) growing.push_back(&line);
    std::vector<std::optional<int>> tries(lines().size());
    for (const Line* line : growing)
        if (odds_.highest(*line) <= thinning_up_to() && months == 1)
            tries[static_cast<std::size_t>(line->number)] =
                luck_.binomial(static_cast<std::int64_t>(odds_.cells(*line).size()), odds_.highest(*line));
    const int war = military_growth(year());
    static const Line* const MILITARY = line_of(BuildingKind::OUTPOST);
    std::vector<std::pair<int, const Line*>> turns;
    for (const Line* line : growing) {
        const auto drawn = tries[static_cast<std::size_t>(line->number)];
        const OwnerFactors factors = owner_factors(*line);
        std::vector<int> cells;
        if (war > 1 && line == MILITARY) cells = hits(*line, std::nullopt, months * war);
        else if (!factors.empty()) cells = hits(*line, std::nullopt, months, factors);
        else if (drawn != 0) cells = hits(*line, drawn, months);
        for (const int flat : cells) turns.emplace_back(flat, line);
    }
    for (const int at : luck_.permutation(static_cast<int>(turns.size()))) {
        const auto [flat, line] = turns[static_cast<std::size_t>(at)];
        turn(*line, grid().cell(flat));
    }
}

// The cells that take a turn on the line. With small chances cells are drawn as if all had the highest one and each
// is kept by how its own compares: so many `tries`, if drawn already. Over many months a cell is drawn as many times
// as it takes turns, on average its chance times the months.
std::vector<int> Growth::hits(const Line& line, std::optional<int> tries, int months, const OwnerFactors& owned) {
    const std::vector<int>& cells = odds_.cells(line);
    std::vector<int> found;
    if (cells.empty()) return found;
    const auto chance = [&](int flat) {
        const auto factor = owned.find(flat);
        return factor == owned.end() ? odds_.chance(line, flat) : odds_.chance(line, flat) * factor->second;
    };
    double most = 1.0;
    for (const auto& [flat, factor] : owned)
        if (std::ranges::binary_search(cells, flat)) most = std::max(most, factor);
    const double highest = odds_.highest(line) * most;
    if (highest <= 0) return found;
    const auto count = static_cast<std::uint32_t>(cells.size());
    const auto keep = [&](const std::vector<int>& tried) {
        std::vector<double> luck;
        for (std::size_t i = 0; i < tried.size(); ++i) luck.push_back(luck_.next());
        for (std::size_t i = 0; i < tried.size(); ++i)
            if (luck[i] * highest < chance(tried[i])) found.push_back(tried[i]);
    };
    if (months > 1) {
        std::vector<int> tried;
        for (std::int64_t left = luck_.poisson(count * highest * months); left > 0; --left) tried.push_back(cells[luck_.below(count)]);
        keep(tried);
    } else if (highest > thinning_up_to()) {
        for (const int flat : cells)
            if (luck_.next_float() < chance(flat)) found.push_back(flat);
    } else {
        if (!tries) tries = luck_.binomial(count, highest);
        if (*tries == 0) return found;
        std::vector<int> tried;
        for (int i = 0; i < *tries; ++i) tried.push_back(cells[luck_.below(count)]);
        std::ranges::sort(tried);
        tried.erase(std::ranges::unique(tried).begin(), tried.end());
        keep(tried);
    }
    std::erase_if(found, [&](int flat) { return !meets_needs(line, flat); });
    return found;
}

}  // namespace rail
