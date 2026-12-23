// Making room on the map (railroads.sim.room): a building in the way of the player's track, station
// or facility goes up again in the nearest cell that will take it, picked among cells as near at
// random by how well their land suits it, and comes down where none within reach will.
#pragma once

#include <set>

#include "../constructions.hpp"
#include "dice.hpp"
#include "shares.hpp"

namespace rail {

// How well the land of a cell suits the line of buildings a kind belongs to, 0 where it can't be; and
// nothing for a kind of no line, which never goes up again.
std::optional<double> suits(BuildingKind kind, const Land& land, Cell cell);

class Room {
public:
    Room(Constructions& built, const Land& land, Shares& shares) : built_(built), land_(land), shares_(shares) {}

    // Makes so much room in a cell, and for track leaving it by `points`, with none of what goes put
    // where the rest of what is being built will lie. Returns the cells whose buildings changed.
    std::set<Cell> move_aside(Cell cell, int units, const std::set<Cell>& keep_clear = {},
                              const std::set<int>* points = nullptr);

private:
    std::set<Cell> move(const Building& building, Dice& dice, const std::set<Cell>& keep_clear);

    Constructions& built_;
    const Land& land_;
    Shares& shares_;
};

}  // namespace rail
