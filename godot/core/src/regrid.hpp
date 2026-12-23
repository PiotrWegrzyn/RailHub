// Moves a game onto a bigger map, as when the player buys land next to it (railroads.sim.move, regrid): every
// cell moves down and right by the rows and columns added above and to the left, and everything the game keeps
// by cell with it. What can be worked out again from what is built, such as the towns and the ways over the
// track, is worked out afresh there.
#pragma once

#include <vector>

#include "constructions.hpp"

namespace rail {

class Game;

struct Move {
    int rows = 0, cols = 0;         // further down and further right
    int from_cols = 0, to_cols = 0;  // how many columns the maps have
    double row_step = 0.0;

    Cell cell(Cell from) const { return {from.row + rows, from.col + cols}; }
    int flat(int from) const { return (from / from_cols + rows) * to_cols + from % from_cols + cols; }
    Point point(Point from) const { return {from.x + cols, from.y + rows * row_step}; }

    void flats(Value& saved) const;  // a list of cells by their numbers
};

// The game as a start on a land its map lies on so many rows and columns down and right, with more buildings
// put up there, those that can stand as the map then is.
Dict regridded(const Game& game, const Land& land, int rows, int cols, const std::vector<Building>& more);

}  // namespace rail
