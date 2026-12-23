#include "room.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <numbers>

#include "../tables.hpp"
#include "clearing.hpp"

namespace rail {

namespace {

constexpr int WATERS = count_of<Terrain>;

// How the land changes a line's chances (railroads.sim.surroundings.Land).
struct LandRules {
    std::array<double, count_of<Vegetation>> vegetation;
    std::array<double, count_of<Relief>> relief;
    std::array<double, count_of<Temperature>> temperature;
    std::array<double, WATERS> water;
    bool minor_rivers, forest_edge, forest_share;
    double beside_mountains, inland_plain;
    int least_forest_nearby;
    std::optional<double> most_latitude;
    std::optional<std::array<double, 4>> region;
};

// A line of buildings that grow one into another, and where its first kind may stand.
struct Line {
    std::vector<BuildingKind> kinds;
    LandRules land;
    std::optional<int> most_per_cell, most_nearby, apart, crowded_at;
    bool one_per_cell;
};

template <class E, std::size_t N>
std::array<double, N> weights(const Value& read, double otherwise = 1.0) {
    std::array<double, N> found;
    found.fill(otherwise);
    for (const auto& [name, weight] : read.dict()) found[static_cast<std::size_t>(named<E>(name))] = weight.real();
    return found;
}

LandRules read_land(const Value& read) {
    LandRules found;
    found.vegetation = weights<Vegetation, count_of<Vegetation>>(read["vegetation"]);
    found.relief = weights<Relief, count_of<Relief>>(read["relief"]);
    found.temperature = weights<Temperature, count_of<Temperature>>(read["temperature"]);
    found.water = weights<Terrain, WATERS>(read["water"]);
    // The sea is salty: unnamed, it does no more than dry land.
    if (!read["water"].dict().has(name_of(Terrain::SEA)))
        found.water[static_cast<std::size_t>(Terrain::SEA)] = found.water[static_cast<std::size_t>(Terrain::LAND)];
    found.minor_rivers = read["minor_rivers"].truth();
    found.forest_edge = read["forest_edge"].truth();
    found.forest_share = read["forest_share"].truth();
    found.beside_mountains = read["beside_mountains"].real();
    found.inland_plain = read["inland_plain"].real();
    found.least_forest_nearby = static_cast<int>(read["least_forest_nearby"].integer());
    if (const Value* most = read.find("most_latitude")) found.most_latitude = most->real();
    if (const Value* box = read.find("region"))
        found.region = {(*box)[0].real(), (*box)[1].real(), (*box)[2].real(), (*box)[3].real()};
    return found;
}

const Line* line_of(BuildingKind kind) {
    static const auto all = [] {
        std::vector<Line> found;
        for (const Value& read : table("ladders", "LADDERS").list()) {
            Line line;
            for (const Value& one : read["kinds"].list()) line.kinds.push_back(named<BuildingKind>(one.text()));
            line.land = read_land(read["land"]);
            const auto maybe = [&](const char* key) -> std::optional<int> {
                const Value* held = read.find(key);
                return held == nullptr ? std::nullopt : std::optional(static_cast<int>(held->integer()));
            };
            line.most_per_cell = maybe("most_per_cell");
            line.most_nearby = maybe("most_nearby");
            line.apart = maybe("apart");
            line.crowded_at = maybe("crowded_at");
            line.one_per_cell = read["one_per_cell"].truth();
            found.push_back(std::move(line));
        }
        return found;
    }();
    static const auto lines = [] {
        std::map<BuildingKind, const Line*> found;
        for (const Line& line : all)
            for (const BuildingKind one : line.kinds) found.try_emplace(one, &line);
        return found;
    }();
    const auto found = lines.find(kind);
    return found == lines.end() ? nullptr : found->second;
}

double weigh(const LandRules& rules, const Land& land, Cell cell) {
    const Ground own = land.ground(cell);
    if (own.terrain != Terrain::LAND) return 0.0;
    const double ground = rules.vegetation[static_cast<std::size_t>(own.vegetation)] *
                          rules.relief[static_cast<std::size_t>(own.relief)] *
                          rules.temperature[static_cast<std::size_t>(own.temperature)];
    if (ground == 0.0) return 0.0;
    if (rules.most_latitude || rules.region) {
        const auto [lon, lat] = land.lonlat(cell);
        if (rules.most_latitude && std::abs(lat) >= *rules.most_latitude) return 0.0;
        if (rules.region) {
            const auto [west, east, south, north] = *rules.region;
            if (lon < west || lon > east || lat < south || lat > north) return 0.0;
        }
    }
    const auto water = [&](Terrain terrain) { return rules.water[static_cast<std::size_t>(terrain)]; };
    double best = 0.0;
    bool wet = false, mountains = false, open_flat = false, open_water = false;
    int forests = own.vegetation == Vegetation::FOREST;
    for (const Cell near : land.grid().neighbours(cell)) {
        const Ground ground = land.ground(near);
        mountains |= ground.relief == Relief::MOUNTAINS;
        if (ground.terrain != Terrain::LAND) {
            wet = true;
            best = std::max(best, water(ground.terrain));
            open_water |= ground.terrain == Terrain::SEA || ground.terrain == Terrain::LAKE;
        } else if (ground.vegetation == Vegetation::FOREST) {
            ++forests;
        } else if (ground.relief == Relief::FLAT) {
            open_flat = true;
        }
    }
    if (rules.minor_rivers && own.stream) {
        wet = true;
        best = std::max(best, water(Terrain::RIVER));
    }
    double weight = ground * (wet ? best : water(Terrain::LAND));
    if (mountains) weight *= rules.beside_mountains;
    if (rules.forest_edge && !open_flat) return 0.0;
    if (forests < rules.least_forest_nearby) return 0.0;
    if (rules.forest_share) weight = weight * forests / static_cast<double>(land.grid().edge_normals().size() + 1);
    if (own.relief == Relief::FLAT && !open_water) weight *= rules.inland_plain;
    return weight;
}

// The people living in a building, as points.
int people_in(BuildingKind kind) {
    static const auto all = [] {
        std::vector<int> found;
        const std::string people = name_of(Points::POPULATION);
        for (const BuildingKind one : all_of<BuildingKind>()) {
            int sum = 0;
            if (const Value* given = table("ladders", "POINTS").find(name_of(one)); given && (*given)[0].text() == people)
                sum += static_cast<int>((*given)[1].integer());
            if (const Value* also = table("ladders", "ALSO_GIVES").find(name_of(one)))
                if (const Value* given = also->find(people)) sum += static_cast<int>(given->integer());
            found.push_back(sum);
        }
        return found;
    }();
    return all[static_cast<std::size_t>(kind)];
}

// Whether the line lets one more of its first kind go up in a cell (Growth.ladder_allows).
bool allows(const Line& line, const Constructions& built, const Grid& grid, Cell cell) {
    static const int nearby = static_cast<int>(table("growth", "NEIGHBOURHOOD_STEPS").integer());
    const BuildingKind first = line.kinds.front();
    const auto on_line = [&](BuildingKind kind) {
        return std::find(line.kinds.begin(), line.kinds.end(), kind) != line.kinds.end();
    };
    const auto sum = [&](int steps, const auto& each) {
        int found = 0;
        for (const Near& near : grid.within(cell, steps))
            for (const Construction& one : built.at(near.cell))
                if (const auto* building = std::get_if<Building>(&one)) found += each(building->kind);
        return found;
    };
    const auto is_first = [&](BuildingKind kind) { return static_cast<int>(kind == first); };
    if (line.most_per_cell) {
        const int held = line.one_per_cell ? sum(0, [&](BuildingKind kind) { return static_cast<int>(on_line(kind)); })
                                           : sum(0, is_first);
        if (held >= *line.most_per_cell) return false;
    }
    if (line.crowded_at && sum(nearby, people_in) >= *line.crowded_at) return false;
    if (line.most_nearby && sum(nearby, is_first) >= *line.most_nearby) return false;
    return !line.apart || sum(*line.apart, [&](BuildingKind kind) { return static_cast<int>(on_line(kind)); }) == 0;
}

}  // namespace

std::optional<double> suits(BuildingKind kind, const Land& land, Cell cell) {
    const Line* line = line_of(kind);
    return line == nullptr ? std::nullopt : std::optional(weigh(line->land, land, cell));
}

std::set<Cell> Room::move_aside(Cell cell, int units, const std::set<Cell>& keep_clear, const std::set<int>* points) {
    Dice dice(cell);
    std::set<Cell> changed;
    for (const Building& one : blocked_by_track(built_, cell, points)) changed.merge(move(one, dice, keep_clear));
    while (built_.space_left(cell) < units) {
        const Buildings here = leaving_order(built_.buildings_at(cell));
        if (here.empty()) break;
        changed.merge(move(here.front(), dice, keep_clear));
    }
    return changed;
}

std::set<Cell> Room::move(const Building& building, Dice& dice, const std::set<Cell>& keep_clear) {
    static const int steps = static_cast<int>(table("room", "SPILL_STEPS").integer());
    const auto [cell, kind] = building;
    const int owned = shares_.lose(cell, kind, 1);
    built_.remove(building);
    const Line* line = line_of(kind);
    if (line == nullptr) return {cell};
    struct Choice {
        Near near;
        double land, luck;
    };
    std::vector<Choice> choices;
    for (const Near& near : land_.grid().within(cell, steps)) {
        const double land = weigh(line->land, land_, near.cell);
        choices.push_back({near, land, std::pow(dice.next(), 1.0 / std::max(land, 1e-12))});
    }
    std::stable_sort(choices.begin(), choices.end(), [](const Choice& a, const Choice& b) {
        return a.near.away != b.near.away ? a.near.away < b.near.away : a.luck > b.luck;
    });
    for (const auto& [near, land, luck] : choices) {
        const Building moved = {near.cell, kind};
        if (near.cell == cell || land <= 0 || keep_clear.contains(near.cell) || built_.why_not(moved)) continue;
        if (kind == line->kinds.front() && !allows(*line, built_, land_.grid(), near.cell)) continue;
        built_.build(moved);
        if (owned > 0) shares_.own(near.cell, kind, owned);
        return {cell, near.cell};
    }
    return {cell};
}

}  // namespace rail
