// Where stations, their platforms and facilities can go and which way they lie, and putting them there
// (the station parts of railroads.sim.routes).
#pragma once

#include <cstdint>
#include <optional>
#include <set>

#include "../constructions.hpp"
#include "clearing.hpp"
#include "room.hpp"

namespace rail {

// Whether a train leaving the cell by this point would run on: into a stop by one of its ends, or onto
// track that comes into the cell beyond by that point.
bool leads_on(const Constructions& built, const Grid& grid, Cell cell, int point);
// The points track may come into or leave a stop by, a bit for each: its ends, or any way it could lie
// while nothing joins it and it may still turn.
std::uint32_t station_ways(const Constructions& built, const Grid& grid, Cell cell);
// The ends a stop beyond the cell turns to for track leaving the cell by this point into its side;
// nothing where track there needs no turn or can't have one.
std::optional<Ends> turned_way(const Constructions& built, const Grid& grid, Cell cell, int point);

// The way a station built in the cell takes its track unless it is turned: along straight track there,
// else towards track that ends pointing into it, else across.
Ends station_way(const Constructions& built, const Grid& grid, Cell cell);

// Why a station can't go there, in the player's words with no full stop.
Problem station_problem(const Constructions& built, const Land& land, Cell cell);
Problem facility_problem(const Constructions& built, const Land& land, int level, Cell station, Facility facility,
                         Cell cell);
bool in_platform_reach(const Grid& grid, Cell station, Cell cell);
// The buildings that make room for a facility: for an engine shed every one there, as for a station.
Buildings facility_site(const Constructions& built, Cell cell, Facility facility);
int space_of(Facility facility);

// Each puts one up, making room for it, and gives the cells that changed: nothing where it can't go.
// `main` is the station a platform belongs to.
std::optional<std::set<Cell>> build_station(Constructions& built, const Land& land, Room& room, Cell cell,
                                            std::optional<Ends> ends, std::optional<Cell> main = std::nullopt);
std::set<Cell> add_facility(Constructions& built, const Grid& grid, Room& room, Cell station, Facility facility,
                            Cell cell, std::optional<Ends> ends);
// A station that moves leaves its platforms and facilities behind to be pulled down.
std::optional<std::set<Cell>> move_station(Constructions& built, const Land& land, Room& room, Cell from, Cell to,
                                           std::optional<Ends> ends);

// On squares, where the railway lies on small squares of its own (Constructions::rails), a station is put on one of
// those: the one its trains stop in, with straight track under its platform on both sides of it. It belongs to the
// cell of the map that small square is part of, one station to a cell, and takes the places of the cells its
// platform and the small squares beside it are part of. Here `built` and `land` are the buildings' own.

// Why a station whose trains stop in this small square can't lie there this way, with no full stop; `moving` is the
// station that would move there, which is not in its own way.
Problem stop_problem(const Constructions& built, const Land& land, Cell stop, Ends ends,
                     std::optional<Cell> moving = std::nullopt);
// The buildings that make room for it, or nothing where one of them can't be moved.
std::optional<Buildings> stop_site(const Constructions& built, Cell stop, Ends ends);
// Puts it up; the cell it is the station of, or nothing where it can't go.
std::optional<Cell> build_stop(Constructions& built, const Land& land, Room& room, Cell stop, Ends ends);
// Takes the station of a cell down, leaving plain track where its trains stopped.
void remove_stop(Constructions& built, Cell station);
// Moves the station of a cell to another small square; the cell it is the station of then.
std::optional<Cell> move_stop(Constructions& built, const Land& land, Room& room, Cell from, Cell stop, Ends ends);

}  // namespace rail
