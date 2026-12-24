#include "novelties.hpp"

#include <algorithm>
#include <cmath>

#include "../money/by.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../words.hpp"
#include "growth.hpp"

namespace rail {

namespace {

const Value& rule(const char* constant) { return table("novelties", constant); }
int number(const char* constant) { return static_cast<int>(rule(constant).integer()); }

double yearly_chance() {
    static const double CHANCE = rule("YEARLY_CHANCE").real();
    return CHANCE;
}

int town_steps() {
    static const int STEPS = number("TOWN_STEPS");
    return STEPS;
}

struct Novelty {
    BuildingKind kind{};
    int from_year = 0;
    std::optional<int> until_year;
    std::string where;         // it goes up, as the player reads it when no place fits
    std::optional<int> least;  // people around the biggest town, for those that go up by it

    bool in_its_time(int year) const { return from_year <= year && !is_over(year); }
    bool is_over(int year) const { return until_year && year > *until_year; }
};

const std::vector<Novelty>& all_novelties() {
    static const auto NOVELTIES = [] {
        std::vector<Novelty> found;
        for (const Value& read : rule("NOVELTIES").list()) {
            Novelty& one = found.emplace_back();
            one.kind = named<BuildingKind>(read["kind"].text());
            one.from_year = static_cast<int>(read["from_year"].integer());
            if (const Value* until = read.find("until_year")) one.until_year = static_cast<int>(until->integer());
            one.where = read["where"].text();
            if (const Value* least = read.find("least")) one.least = static_cast<int>(least->integer());
        }
        return found;
    }();
    return NOVELTIES;
}

const Novelty& novelty_of(BuildingKind kind) {
    const auto found = std::ranges::find(all_novelties(), kind, &Novelty::kind);
    if (found == all_novelties().end()) throw Wrong("A " + name_of(kind) + " is no novelty");
    return *found;
}

// The Summer Games as they were held, and from FUTURE_OLYMPICS on every four years for ever.
bool is_olympic(int year) {
    static const int FUTURE = number("FUTURE_OLYMPICS");
    static const Ints PAST = rule("PAST_OLYMPIC_YEARS").ints();
    if (year >= FUTURE) return (year - FUTURE) % 4 == 0;
    return std::ranges::find(PAST, year) != PAST.end();
}

// How many people live around each cell.
std::vector<double> people_around(const Growth& growth) {
    const Census& census = growth.census();
    std::vector<double> found;
    for (int flat = 0; flat < growth.grid().count(); ++flat) found.push_back(census.nearby(Points::POPULATION, flat));
    return found;
}

// The cell of the highest value, the first of them if several.
int highest(const std::vector<double>& values) { return static_cast<int>(std::ranges::max_element(values) - values.begin()); }

// As near as it can to the biggest town, once it has so many people around.
std::optional<Cell> by_biggest(const Growth& growth, BuildingKind kind, int least) {
    const std::vector<double> near = people_around(growth);
    const int town = highest(near);
    if (near[static_cast<std::size_t>(town)] < least) return std::nullopt;
    return growth.built().nearest_free(kind, growth.grid().cell(town), town_steps());
}

template <class Is>
std::vector<int> cells_where(const Growth& growth, Is is) {
    std::vector<int> found;
    for (int flat = 0; flat < growth.grid().count(); ++flat)
        if (is(growth.land().ground(growth.grid().cell(flat)))) found.push_back(flat);
    return found;
}

// Marks the cells at most so many steps from any of these.
std::vector<bool> spread(const Growth& growth, std::vector<int> edge, int steps) {
    const Census& census = growth.census();
    std::vector<bool> found(static_cast<std::size_t>(growth.grid().count()));
    for (const int flat : edge) found[static_cast<std::size_t>(flat)] = true;
    for (int step = 0; step < steps; ++step) {
        std::vector<int> next;
        for (const int flat : edge)
            for (int side = 0; side < census.sides(); ++side) {
                const int beside = census.beside(flat)[side];
                if (beside < 0 || found[static_cast<std::size_t>(beside)]) continue;
                found[static_cast<std::size_t>(beside)] = true;
                next.push_back(beside);
            }
        edge = std::move(next);
    }
    return found;
}

// A free cell drawn by weight, trying the likeliest draws first.
std::optional<Cell> drawn(const Growth& growth, BuildingKind kind, const std::vector<double>& weights, Luck& luck) {
    static const auto TRIES = static_cast<std::size_t>(number("SPACE_CENTER_TRIES"));
    std::vector<std::pair<double, int>> draws;
    for (std::size_t flat = 0; flat < weights.size(); ++flat)
        if (weights[flat] > 0) draws.emplace_back(-std::pow(luck.next(), 1.0 / weights[flat]), static_cast<int>(flat));
    const auto tried = draws.begin() + static_cast<std::ptrdiff_t>(std::min(TRIES, draws.size()));
    std::partial_sort(draws.begin(), tried, draws.end());
    for (auto draw = draws.begin(); draw != tried; ++draw) {
        const Cell cell = growth.grid().cell(draw->second);
        if (!growth.built().why_not(Building{cell, kind})) return cell;
    }
    return std::nullopt;
}

std::vector<double> weights_where(const Growth& growth, const std::vector<int>& cells) {
    std::vector<double> found(static_cast<std::size_t>(growth.grid().count()));
    for (const int flat : cells) found[static_cast<std::size_t>(flat)] = 1.0;
    return found;
}

// Anywhere on flat land, much likelier near military ground.
std::optional<Cell> place_space_center(const Growth& growth, BuildingKind kind, Luck& luck) {
    static const double NEAR_MILITARY = rule("NEAR_MILITARY").real();
    static const int STEPS = number("MILITARY_STEPS");
    const auto flat_land = cells_where(growth, [](const Ground& ground) {
        return ground.terrain == Terrain::LAND && ground.relief == Relief::FLAT;
    });
    std::vector<int> military;
    for (const Cell cell : growth.garrisons()) military.push_back(growth.grid().flat(cell));
    const std::vector<bool> near = spread(growth, std::move(military), STEPS);
    std::vector<double> weights = weights_where(growth, flat_land);
    for (const int flat : flat_land)
        if (near[static_cast<std::size_t>(flat)]) weights[static_cast<std::size_t>(flat)] = NEAR_MILITARY;
    return drawn(growth, kind, weights, luck);
}

// Only once a skyscraper stands: as near as it can to the one with most people around.
std::optional<Cell> place_pear_hq(const Growth& growth, BuildingKind kind) {
    const Census& census = growth.census();
    const std::vector<int> towers = census.cells_with(BuildingKind::SKYSCRAPER);
    if (towers.empty()) return std::nullopt;
    const int best = *std::ranges::max_element(towers, {}, [&](int flat) { return census.nearby(Points::POPULATION, flat); });
    return growth.built().nearest_free(kind, growth.grid().cell(best), town_steps());
}

// By the biggest town, best on a hill or a river.
std::optional<Cell> place_royal_palace(const Growth& growth, BuildingKind kind, Luck& luck) {
    constexpr double ON_HILL = 3.0, BY_RIVER = 3.0;
    const std::vector<double> people = people_around(growth);
    const int town = highest(people);
    if (people[static_cast<std::size_t>(town)] < 1) return std::nullopt;
    const auto by_river =
        spread(growth, cells_where(growth, [](const Ground& ground) { return ground.terrain == Terrain::RIVER; }), 1);
    std::vector<double> weights(people.size());
    for (const Near& near : growth.grid().within(growth.grid().cell(town), town_steps())) {
        const auto at = static_cast<std::size_t>(growth.grid().flat(near.cell));
        const double hill = growth.land().ground(near.cell).relief == Relief::HILLS ? ON_HILL : 1.0;
        weights[at] = hill * (by_river[at] ? BY_RIVER : 1.0) / (1 + near.away);
    }
    return drawn(growth, kind, weights, luck);
}

// In the hills and mountains, where salt is mined.
std::optional<Cell> place_salt_cathedral(const Growth& growth, BuildingKind kind, Luck& luck) {
    const auto rocky = cells_where(growth, [](const Ground& ground) {
        return ground.terrain == Terrain::LAND && ground.relief != Relief::FLAT;
    });
    return drawn(growth, kind, weights_where(growth, rocky), luck);
}

// In hills beside a river or a lake.
std::optional<Cell> place_spa(const Growth& growth, BuildingKind kind, Luck& luck) {
    const auto by_water = spread(growth, cells_where(growth, [](const Ground& ground) {
        return ground.terrain == Terrain::RIVER || ground.terrain == Terrain::LAKE;
    }), 1);
    auto hills = cells_where(growth, [](const Ground& ground) {
        return ground.terrain == Terrain::LAND && ground.relief == Relief::HILLS;
    });
    std::erase_if(hills, [&](int flat) { return !by_water[static_cast<std::size_t>(flat)]; });
    return drawn(growth, kind, weights_where(growth, hills), luck);
}

}  // namespace

std::optional<ByTown> by_biggest_town(Growth& growth, BuildingKind kind, const std::vector<Cell>& away_from, bool by_stations) {
    static const double PULL = rule("STATION_PULL").real();
    static const int REACH = number("STATION_REACH"), APART = number("HOSTS_APART");
    const Grid& grid = growth.grid();
    std::vector<double> near = people_around(growth);
    const auto people = [&](Cell cell) -> double& { return near[static_cast<std::size_t>(grid.flat(cell))]; };
    if (by_stations)
        for (const Near& one : grid.within_any(growth.built().stations(), REACH)) people(one.cell) *= PULL;
    for (const Near& one : grid.within_any(away_from, APART)) people(one.cell) = -1.0;
    const Cell town = grid.cell(highest(near));
    if (people(town) <= 0) return std::nullopt;
    const auto cell = growth.built().nearest_free(kind, town, town_steps());
    if (!cell) return std::nullopt;
    growth.build({*cell, kind});
    return ByTown{town, *cell};
}

Novelties Novelties::pick(int land_cells, Luck& luck) {
    const double land = land_cells / table("tilemap", "REFERENCE_LAND").real();
    // How many a place with so much land gets, of so many a game on the reference one.
    const auto many = [&](const char* constant) {
        const auto low = rule(constant)[0].integer(), high = rule(constant)[1].integer();
        const double per_game = static_cast<double>(low + luck.below(static_cast<std::uint32_t>(high - low + 1)));
        return std::max(1, static_cast<int>(whole(per_game * land)));
    };
    const int all = static_cast<int>(all_novelties().size());
    Novelties found;
    found.any_ = true;
    std::vector<int> chosen = luck.some_of(all, std::min(all, many("NOVELTIES_PER_GAME")));
    std::ranges::sort(chosen);
    for (const int one : chosen) found.picked_.push_back(all_novelties()[static_cast<std::size_t>(one)].kind);
    found.olympic_chance_ = std::min(rule("MOST_OLYMPIC_CHANCE").real(), rule("OLYMPIC_CHANCE").real() * land);
    found.railway_works_ = many("RAILWAY_WORKS_PER_GAME");
    return found;
}

void Novelties::load(const Value& read) {
    *this = {};
    if (!read) return;
    any_ = true;
    picked_ = names_in<BuildingKind>(read["picked"]);
    olympic_chance_ = read["olympic_chance"].real();
    for (const BuildingKind kind : names_in<BuildingKind>(read["built"])) built_.insert(kind);
    for (const Value& cell : read["hosts"].list()) hosts_.push_back(cell.cell());
    railway_works_ = static_cast<int>(read["railway_works"].integer());
    for (const Value& cell : read["works"].list()) works_.push_back(cell.cell());
}

Value Novelties::value() const {
    if (!any_) return {};
    const auto as_it_is = [](Cell cell) { return cell; };
    return Dict{{"picked", listed(picked_, name_of<BuildingKind>)},
                {"olympic_chance", olympic_chance_},
                {"built", listed(built_, name_of<BuildingKind>)},
                {"hosts", listed(hosts_, as_it_is)},
                {"railway_works", railway_works_},
                {"works", listed(works_, as_it_is)}};
}

std::optional<Cell> Novelties::place(const Growth& growth, BuildingKind kind, Luck& luck) const {
    if (const auto least = novelty_of(kind).least) return by_biggest(growth, kind, *least);
    switch (kind) {
        case BuildingKind::ROYAL_PALACE: return place_royal_palace(growth, kind, luck);
        case BuildingKind::SALT_CATHEDRAL: return place_salt_cathedral(growth, kind, luck);
        case BuildingKind::SPA_RESORT: return place_spa(growth, kind, luck);
        case BuildingKind::SPACE_CENTER: return place_space_center(growth, kind, luck);
        case BuildingKind::PEAR_HQ: return place_pear_hq(growth, kind);
        default: throw Wrong("There is no rule for where a " + name_of(kind) + " goes up");
    }
}

void Novelties::year(Growth& growth) {
    static const int WORKS_YEAR = number("RAILWAY_WORKS_YEAR");
    if (!any_) return;
    Luck& luck = growth.luck();
    const int year = growth.year();
    for (const BuildingKind kind : picked_) {
        if (built_.contains(kind) || !novelty_of(kind).in_its_time(year) || luck.next() >= yearly_chance()) continue;
        if (const auto cell = place(growth, kind, luck)) {
            growth.build({*cell, kind});
            built_.insert(kind);
        }
    }
    if (is_olympic(year) && luck.next() < olympic_chance_) host(growth);
    if (year >= WORKS_YEAR && static_cast<int>(works_.size()) < railway_works_ && luck.next() < yearly_chance())
        railway_works(growth);
}

void Novelties::on_new_land(Growth& growth, int year, int first, Luck& luck) {
    static const double SHARE = table("land", "NOVELTY_SHARE").real();
    for (const BuildingKind kind : picked_) {
        if (built_.contains(kind)) continue;
        const Novelty& novelty = novelty_of(kind);
        const int years = std::min(year, novelty.until_year.value_or(year)) - std::max(first, novelty.from_year);
        const double chance = years <= 0 ? 0.0 : SHARE * (1 - std::pow(1 - yearly_chance(), years));
        if (luck.next() >= chance) continue;
        if (const auto cell = place(growth, kind, luck)) {
            growth.build({*cell, kind});
            built_.insert(kind);
        }
    }
}

// A stadium in the biggest town far enough from every earlier host.
bool Novelties::host(Growth& growth) {
    const auto put = by_biggest_town(growth, BuildingKind::OLYMPIC_STADIUM, hosts_);
    if (put) hosts_.push_back(put->town);
    return put.has_value();
}

// By the biggest town with none near it yet, the player's stations drawing them.
bool Novelties::railway_works(Growth& growth) {
    const auto put = by_biggest_town(growth, BuildingKind::RAILWAY_WORKS, works_, true);
    if (put) works_.push_back(put->cell);
    return put.has_value();
}

std::vector<Novelties::Told> Novelties::odds(const Growth& growth) const {
    static const int WORKS_YEAR = number("RAILWAY_WORKS_YEAR"), PULL = number("STATION_PULL");
    std::vector<Told> found;
    if (!any_) return found;
    const int year = growth.year();
    const auto not_before = [](int from) { return "Not before " + std::to_string(from) + "."; };
    for (const BuildingKind kind : picked_) {
        const Novelty& novelty = novelty_of(kind);
        Told& told = found.emplace_back(kind, yearly_chance(), "a year from " + std::to_string(novelty.from_year));
        if (novelty.until_year) told.when += " to " + std::to_string(*novelty.until_year);
        Luck luck(0u);
        if (built_.contains(kind)) {
            told.why_none = "Built: one a game.";
        } else if (year < novelty.from_year) {
            told.why_none = not_before(novelty.from_year);
        } else if (novelty.is_over(year)) {
            told.why_none = "Only until " + std::to_string(*novelty.until_year) + ".";
        } else if (!place(growth, kind, luck)) {
            told.why_none = "No place fits now: it goes up " + novelty.where;
            if (novelty.least) {
                const std::vector<double> near = people_around(growth);
                *told.why_none += ", and the biggest town has " + std::to_string(static_cast<int>(std::ranges::max(near)));
            }
            *told.why_none += ".";
        }
    }
    int games = year;
    while (!is_olympic(games)) ++games;
    found.emplace_back(BuildingKind::OLYMPIC_STADIUM, olympic_chance_,
                       "in each Summer Games year, next in " + std::to_string(games) + ", in the biggest town without one");
    const int works = static_cast<int>(works_.size());
    Told& told = found.emplace_back(BuildingKind::RAILWAY_WORKS, yearly_chance(),
                                    "a year, " + std::to_string(works) + " of " + std::to_string(railway_works_) +
                                        " built, by the biggest town with none near, a town by your stations counting " +
                                        counted(PULL) + " times");
    if (works >= railway_works_) told.why_none = "All " + std::to_string(railway_works_) + " this map gets stand.";
    else if (year < WORKS_YEAR) told.why_none = not_before(WORKS_YEAR);
    return found;
}

}  // namespace rail
