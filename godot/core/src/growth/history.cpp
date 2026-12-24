// What history changes on the map (railroads.sim.happenings): garrisons the year before a war, gun factories as it
// begins, soldiers who go home as it ends, and towers that fall. Its news is Company's and its pilgrims are Trade's.
#include <algorithm>
#include <functional>

#include "../tables.hpp"
#include "../trade/events.hpp"
#include "../trade/trade.hpp"
#include "growth.hpp"

namespace rail {

namespace {

const Value& rules(const char* constant) { return table("happenings", constant); }

int whole(const Value& value) { return static_cast<int>(value.integer()); }

std::vector<Building> standing_of(const Constructions& built, const std::vector<BuildingKind>& kinds) {
    std::vector<Building> found;
    for (const Cell cell : built.cells())
        for (const Building& one : built.buildings_at(cell))
            if (std::ranges::find(kinds, one.kind) != kinds.end()) found.push_back(one);
    return found;
}

// The cells at most so many steps from any of these, by number.
std::vector<bool> spread(const Grid& grid, const std::set<Cell>& cells, int steps) {
    std::vector<bool> reached(static_cast<std::size_t>(grid.count()), false);
    std::vector<Cell> edge(cells.begin(), cells.end());
    for (const Cell cell : edge) reached[static_cast<std::size_t>(grid.flat(cell))] = true;
    for (; steps > 0; --steps) {
        std::vector<Cell> further;
        for (const Cell cell : edge)
            for (const Cell near : grid.neighbours(cell))
                if (auto here = reached[static_cast<std::size_t>(grid.flat(near))]; !here) {
                    here = true;
                    further.push_back(near);
                }
        edge = std::move(further);
    }
    return reached;
}

// Up to `size` cells of open ground grown out from one of them, which are open no more.
std::vector<Cell> patch_from(const Grid& grid, std::vector<bool>& open, Cell start, int size, Luck& luck) {
    std::vector<Cell> patch, edge;
    const auto take = [&](Cell cell) {
        open[static_cast<std::size_t>(grid.flat(cell))] = false;
        patch.push_back(cell);
        edge.push_back(cell);
    };
    take(start);
    while (!edge.empty() && static_cast<int>(patch.size()) < size) {
        const auto at = edge.begin() + luck.below(static_cast<std::uint32_t>(edge.size()));
        const Cell here = *at;
        edge.erase(at);
        for (const Cell near : grid.neighbours(here))
            if (open[static_cast<std::size_t>(grid.flat(near))] && static_cast<int>(patch.size()) < size) take(near);
    }
    return patch;
}

}  // namespace

void Growth::happen(const Turn& turn) {
    if (turn.new_year())
        for (const Event& event : events()) {
            if (event.war && event.year == turn.year + 1) new_garrisons();
            if (event.war && event.year + event.years == turn.year) disband();
        }
    Trade& trade = game_.module<Trade>();
    for (const Event& event : events()) {
        if (event.year != turn.year || event.month != turn.month || (event.east_only && !trade.kinds().east())) continue;
        if (event.war) open_gun_factories();
        if (event.towers_fall > 0) fell_towers(event.towers_fall);
    }
    trade.lead_pilgrims(turn);
}

void Growth::new_garrisons() {
    static const int MANY = whole(rules("NEW_GARRISONS")), APART = whole(rules("GARRISONS_APART"));
    static const int SMALLEST = whole(rules("GARRISON_SIZE")[0]), BIGGEST = whole(rules("GARRISON_SIZE")[1]);
    std::vector<bool> open(static_cast<std::size_t>(grid().count()));
    for (int flat = 0; flat < grid().count(); ++flat) {
        const Cell cell = grid().cell(flat);
        const Ground ground = land_.ground(cell);
        open[static_cast<std::size_t>(flat)] = ground.terrain == Terrain::LAND && ground.relief != Relief::MOUNTAINS &&
                                               !garrisons_.contains(cell) && !land_.is_locked(cell);
    }
    for (int i = 0; i < MANY; ++i) {
        const std::vector<bool> near = spread(grid(), garrisons_, APART);
        std::vector<int> starts;
        for (int flat = 0; flat < grid().count(); ++flat)
            if (open[static_cast<std::size_t>(flat)] && !near[static_cast<std::size_t>(flat)]) starts.push_back(flat);
        if (starts.empty()) return;
        const Cell start = grid().cell(starts[luck_.below(static_cast<std::uint32_t>(starts.size()))]);
        const int size = SMALLEST + static_cast<int>(luck_.below(static_cast<std::uint32_t>(BIGGEST - SMALLEST + 1)));
        const std::vector<Cell> patch = patch_from(grid(), open, start, size, luck_);
        garrisons_.insert(patch.begin(), patch.end());
        muster(patch);
    }
}

// A base and its outposts, each in the first cell of the patch, taken in any order, that has room for it.
void Growth::muster(const std::vector<Cell>& patch) {
    static const int OUTPOSTS = whole(rules("GARRISON_OUTPOSTS"));
    std::vector<BuildingKind> kinds = {BuildingKind::BASE};
    kinds.insert(kinds.end(), static_cast<std::size_t>(OUTPOSTS), BuildingKind::OUTPOST);
    for (const BuildingKind kind : kinds)
        for (const int at : luck_.permutation(static_cast<int>(patch.size()))) {
            const Building building = {patch[static_cast<std::size_t>(at)], kind};
            if (built_.why_not(building)) continue;
            build(building);
            break;
        }
}

void Growth::disband() {
    static const double LOSSES = rules("WAR_LOSSES").real();
    const std::vector<Building> military = standing_of(built_, line_of(BuildingKind::OUTPOST)->kinds);
    std::vector<int> gone = luck_.some_of(static_cast<int>(military.size()),
                                          static_cast<int>(static_cast<double>(military.size()) * LOSSES));
    std::ranges::sort(gone);
    std::set<Cell> cells;
    for (const int at : gone) {
        const Building& one = military[static_cast<std::size_t>(at)];
        take_down(one);
        cells.insert(one.cell);
    }
    disbanded_ = static_cast<int>(cells.size());
}

// The skyscrapers with the most people around first.
void Growth::fell_towers(int count) {
    std::vector<Building> towers = standing_of(built_, {BuildingKind::SKYSCRAPER});
    std::ranges::stable_sort(towers, std::greater(), [&](const Building& one) { return census_.nearby(Points::POPULATION, one.cell); });
    if (towers.size() > static_cast<std::size_t>(count)) towers.resize(static_cast<std::size_t>(count));
    for (const Building& tower : towers) take_down(tower);
}

// By the biggest towns, twice as many on a map with no port.
void Growth::open_gun_factories() {
    static const int MANY = whole(rules("WAR_GUN_FACTORIES"));
    static const auto PORTS = names_in<BuildingKind>(table("constructions", "PORT_KINDS"));
    const bool port = std::ranges::any_of(PORTS, [&](BuildingKind kind) { return census_.standing(kind) > 0; });
    for (int left = port ? MANY : 2 * MANY; left > 0; --left) {
        const auto built = by_biggest_town(*this, BuildingKind::GUN_FACTORY, gun_factories_);
        if (!built) return;
        gun_factories_.push_back(built->town);
    }
}

}  // namespace rail
