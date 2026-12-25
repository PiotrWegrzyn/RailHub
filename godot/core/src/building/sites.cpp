#include "sites.hpp"

#include <algorithm>

#include "../tables.hpp"
#include "stations.hpp"

namespace rail {

namespace {

const char* const CANT_MOVE = "a building here can't be moved";

int steps_of(const char* from, const char* name) { return static_cast<int>(table(from, name).integer()); }

bool near(const Grid& grid, Cell from, Cell to, int steps) {
    const std::vector<Near> around = grid.within(from, steps);
    return std::any_of(around.begin(), around.end(), [&](const Near& one) { return one.cell == to; });
}

Ends in_order(int a, int b) { return {std::min(a, b), std::max(a, b)}; }

bool has(Ends ends, int point) { return ends[0] == point || ends[1] == point; }

// Whether a stop may still turn: one without platforms of its own that nothing joins at either end.
bool can_turn(const Constructions& built, const Grid& grid, Cell cell) {
    if (!built.is_stop(cell) || !built.platforms(cell).empty()) return false;
    const Ends ends = built.station_ends(cell);
    return !leads_on(built, grid, cell, ends[0]) && !leads_on(built, grid, cell, ends[1]);
}

void take_up_track(Constructions& built, Cell cell) {
    for (const Track& piece : built.track_at(cell)) built.remove(piece);
}

}  // namespace

bool leads_on(const Constructions& built, const Grid& grid, Cell cell, int point) {
    const auto [beyond, entry] = grid.track_exit(cell, point);
    if (!grid.contains(beyond)) return false;
    if (built.is_stop(beyond)) return has(built.station_ends(beyond), entry);
    for (const Construction& one : built.at(beyond))
        if (const auto* track = std::get_if<Track>(&one); track && track->ends_at(entry)) return true;
    return false;
}

std::uint32_t station_ways(const Constructions& built, const Grid& grid, Cell cell) {
    std::uint32_t found = 0;
    if (!can_turn(built, grid, cell)) {
        for (const int point : built.station_ends(cell)) found |= 1u << point;
        return found;
    }
    for (const int point : grid.track_ends())
        if (!built.way_problem({point, grid.opposite(point)})) found |= 1u << point;
    return found;
}

std::optional<Ends> turned_way(const Constructions& built, const Grid& grid, Cell cell, int point) {
    const auto [beyond, entry] = grid.track_exit(cell, point);
    if (!grid.contains(beyond) || !built.is_stop(beyond)) return std::nullopt;
    if (has(built.station_ends(beyond), entry) || !can_turn(built, grid, beyond)) return std::nullopt;
    const Ends way = in_order(entry, grid.opposite(entry));
    return built.way_problem(way) ? std::nullopt : std::optional(way);
}

Ends station_way(const Constructions& built, const Grid& grid, Cell cell) {
    for (const Track& piece : built.track_at(cell))
        if (grid.opposite(piece.ends[0]) == piece.ends[1] && grid.is_track_end(piece.ends[0])) return piece.ends;
    for (const int point : grid.track_ends()) {
        const auto [beyond, entry] = grid.track_exit(cell, point);
        if (!grid.contains(beyond)) continue;
        for (const Track& piece : built.track_at(beyond))
            if (piece.ends_at(entry)) return in_order(point, grid.opposite(point));
    }
    return {0, grid.opposite(0)};
}

Problem station_problem(const Constructions& built, const Land& land, Cell cell) {
    if (!land.grid().contains(cell)) return "that is off the map";
    const Ground ground = land.ground(cell);
    if (built.station_at(cell) != nullptr) return "there is a station here already";
    if (built.annex_at(cell) != nullptr) return "a station facility stands here";
    if (ground.terrain == Terrain::RIVER) return "stations can't stand in a river";
    if (ground.terrain != Terrain::LAND) return "stations can't stand on water";
    if (land.is_locked(cell)) return "this land is not yours yet";
    if (ground.relief == Relief::MOUNTAINS) return "stations can't stand on mountains";
    if (!station_site(built, cell)) return CANT_MOVE;
    return std::nullopt;
}

bool in_platform_reach(const Grid& grid, Cell station, Cell cell) {
    static const int steps = steps_of("railway", "PLATFORM_REACH");
    return near(grid, station, cell, steps);
}

int space_of(Facility facility) {
    return static_cast<int>(table("constructions", "ANNEX_SPACE")[name_of(facility)].integer());
}

Problem facility_problem(const Constructions& built, const Land& land, int level, Cell station, Facility facility,
                         Cell cell) {
    static const int reach = steps_of("facilities", "REACH");
    const FacilityRules& rules = rules_of(facility);
    if (!rules.placed) return "it goes in the station itself";
    const Station* found = built.station_at(station);
    if (found == nullptr || found->main) return "there is no station here";
    if (level < rules.level) return "the station must be raised to level " + std::to_string(rules.level) + " first";
    if (built.annexes(station).contains(facility)) return "the station has " + name_of(facility) + " already";
    const std::vector<Cell> own = built.station_cells(station);
    if (std::none_of(own.begin(), own.end(), [&](Cell one) { return near(land.grid(), one, cell, reach); }))
        return "it must stand within " + std::to_string(reach) + " cells of the station or a platform";
    if (built.station_at(cell) != nullptr || built.annex_at(cell) != nullptr)
        return "the cell has a station or a facility in it";
    if (land.is_locked(cell)) return "this land is not yours yet";
    const Ground ground = land.ground(cell);
    if (ground.terrain != Terrain::LAND) return "facilities can't stand on water";
    const List& stands_on = table("constructions", "STATION_RELIEF").list();
    if (std::none_of(stands_on.begin(), stands_on.end(),
                     [&](const Value& one) { return one.text() == name_of(ground.relief); }))
        return "facilities can't stand on " + name_of(ground.relief);
    if (facility == Facility::ENGINE_SHED) return station_site(built, cell) ? Problem() : CANT_MOVE;
    int room = built.space_left(cell);
    for (const Building& one : built.buildings_at(cell)) room += built.space_of(one.kind);
    if (room < space_of(facility)) return "the track leaves no room for it";
    if (!clearing(built, cell, space_of(facility))) return CANT_MOVE;
    return std::nullopt;
}

Buildings facility_site(const Constructions& built, Cell cell, Facility facility) {
    const auto found =
        facility == Facility::ENGINE_SHED ? station_site(built, cell) : clearing(built, cell, space_of(facility));
    return found.value_or(Buildings());
}

std::optional<std::set<Cell>> build_station(Constructions& built, const Land& land, Room& room, Cell cell,
                                            std::optional<Ends> ends, std::optional<Cell> main) {
    if (station_problem(built, land, cell) || (ends && built.way_problem(*ends))) return std::nullopt;
    const Station station = {cell, ends ? *ends : station_way(built, land.grid(), cell), main};
    take_up_track(built, cell);
    std::set<Cell> changed = room.move_aside(cell, built.cell_space());
    built.build(station);
    changed.insert(cell);
    return changed;
}

std::set<Cell> add_facility(Constructions& built, const Grid& grid, Room& room, Cell station, Facility facility,
                            Cell cell, std::optional<Ends> ends) {
    Annex annex;
    annex.cell = cell;
    annex.facility = facility;
    annex.station = station;
    if (facility == Facility::ENGINE_SHED) {
        annex.ends = ends ? *ends : station_way(built, grid, cell);
        take_up_track(built, cell);
    }
    std::set<Cell> changed = room.move_aside(cell, built.room_needed(annex));
    built.build(annex);
    changed.insert(cell);
    return changed;
}

std::optional<std::set<Cell>> move_station(Constructions& built, const Land& land, Room& room, Cell from, Cell to,
                                           std::optional<Ends> ends) {
    const Station* found = built.station_at(from);
    if (to == from || found == nullptr || found->main || !station_site(built, to)) return std::nullopt;
    const Station station = *found;
    built.remove(station);
    auto changed = build_station(built, land, room, to, ends);
    if (!changed) {
        built.build(station);
        return std::nullopt;
    }
    changed->merge(remove_added(built, from));
    changed->insert(from);
    return changed;
}

}  // namespace rail
