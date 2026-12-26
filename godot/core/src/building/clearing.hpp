// What clearing things away costs, and which buildings go (railroads.sim.demolition, room, anger):
// buildings moved aside for track, a station or a facility, and what the bulldozer takes down.
#pragma once

#include <optional>
#include <set>
#include <string>
#include <vector>

#include "../constructions.hpp"
#include "shares.hpp"

namespace rail {

using Buildings = std::vector<Building>;

// What taking one building down costs before anger; nothing for the one-off ones, which can't be.
std::optional<double> demolition_price(BuildingKind kind);
bool is_one_off(BuildingKind kind);

double surcharge(int anger);  // how many times its price moving a building costs
int cooled(int anger);
int cooling_year(int year);  // the first from this one on that anger cools in

// The smallest first, as buildings leave a cell to make room.
Buildings leaving_order(Buildings buildings);
// Those taking half the cell that track leaving it by these points leaves no half to stand on; on squares, where the
// railway lies apart, those taking a row of three places that a railway on the places `under` leaves no row for.
Buildings blocked_by_track(const Constructions& built, Cell cell, const std::set<int>* points,
                           const unsigned* under = nullptr);
// The buildings that must leave for so much room, in the order they go, and for track leaving by
// `points` or lying on the places `under`; nothing where one of them can't be moved.
std::optional<Buildings> clearing(const Constructions& built, Cell cell, int units, const std::set<int>* points = nullptr,
                                  const unsigned* under = nullptr);
// Every building in the cell, for a station: its track gives way for free.
std::optional<Buildings> station_site(const Constructions& built, Cell cell);

// The buildings of these that are not all the player's own, whose moving angers people.
Buildings strangers(const Buildings& leaving, const Shares& shares);
double leaving_price(const Buildings& leaving, int anger, const Shares& shares);

// What the bulldozer takes in a cell: all but one-off buildings, or its track alone.
std::vector<Construction> bulldozed(const Constructions& built, Cell cell, BulldozeFilter only);
// Nothing where there is nothing for it to take.
std::optional<double> bulldoze_price(const Constructions& built, const Land& land, Cell cell, int anger,
                                     const Shares& shares, BulldozeFilter only);

// Takes down every platform and facility of a station; their cells.
std::set<Cell> remove_added(Constructions& built, Cell station);
// Takes up the track beside an emptied cell that led only into it off a junction; its cells.
std::set<Cell> remove_dead_branches(Constructions& built, const Grid& grid, Cell cell);

}  // namespace rail
