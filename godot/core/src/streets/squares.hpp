// The towns of a map of squares: what the nine places of each town cell are laid with, by the rules that fill the
// sixths of a hexagon (town.hpp), and where the layouts of plots, which are drawn up on sixths, come to lie on a
// square.
#pragma once

#include <vector>

#include "../constructions.hpp"
#include "layouts.hpp"
#include "roads.hpp"

namespace rail::streets {

// What a town cell of a map of squares holds.
struct Block {
    bool roaded = false;           // a road runs all round it, but along water
    Filler level = Filler::NONE;   // what its free places are: a garden, vegetables, a park, a square or a market
    unsigned taken = 0;            // a bit for each place something stands on or the railway lies on
    unsigned stream = 0;           // the sides a minor river leaves it by, as Land::stream
    // The ground of all of it: the land's own, a lawn or paving.
    Floor floor() const;
    // The same cell as the sixths of a hexagon, by which its plots are laid out: a sixth is a plot unless every
    // place it lies over is taken.
    Sixths sixths() const;
};

class SquareTown {
public:
    SquareTown(const Constructions& built, const Land& land) : built_(built), land_(land) {}
    // Brings it up to what stands on the map now, with asphalt on the streets of towns once people drive.
    void follow(bool motoring);
    const Block& at(Cell cell) const { return blocks_[static_cast<std::size_t>(land_.grid().flat(cell))]; }
    // What the road between two cells sharing a side is surfaced with, by the busier of them; NO_ROAD where none
    // runs: one runs round every town cell where land lies across the side, and from each loose piece of road to
    // the nearest other by the shortest way round the cells, as on hexagons.
    Surface road(Cell one, Cell other) const;
    // Whether a spot of a cell, so far from its middle in cells, lies on a place nothing stands on and inside the
    // road round it.
    bool is_free(Cell cell, Point from_middle) const;
    // The same for something that reaches so far round its spot, in cells: no taken place lies within that.
    bool has_room(Cell cell, Point from_middle, double room) const;

    // Where a spot of a hexagon, so far from its middle in cells, comes to lie in a square: as far towards the
    // side or corner it looks at as it was towards the hexagon's. And by how many degrees what stood square to the
    // hexagon's side there turns to stand square to the square's.
    static Point onto_square(Point from_middle);
    static double turn_at(Point from_middle);

private:
    const Constructions& built_;
    const Land& land_;
    // The side a cell shares with the one west of it (0) or north of it (1), by number, or -1 off the map.
    int edge(Cell cell, int side) const;

    std::vector<Block> blocks_;
    std::vector<Surface> roads_;  // two to a cell: along its western side and along its northern one
    int version_ = -1;
    bool motoring_ = false;
};

}  // namespace rail::streets
