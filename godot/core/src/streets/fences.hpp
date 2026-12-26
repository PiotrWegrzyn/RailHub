// The fences round the buildings of a cell (scenery._fences): along each side of it the sixths a building takes
// face, in the style of its kind, with a gate in the colour of its rarity on the side nearest the viewer.
#pragma once

#include <vector>

#include "../constructions.hpp"
#include "rails.hpp"

namespace rail::streets {

struct Fence {
    int side = 0;
    int style = 0;  // among the styles of the table
    int gate = 0;   // none, or 1 and the place of the building's rarity among them
    int on_track = 0;  // which of its LENGTHS would stand on the bed of track, added up
};

std::vector<Fence> fences_of(const Constructions& built, const Land& land, const Rails& rails, Cell cell, double viewer);
// The same in a cell of a map of squares, whose buildings stand on its nine places: a fence along the third of a
// side each place on the rim of the block lies by. There a fence's `side` is the side, counted from the east round
// through the south, and four times which third of it, counted the way the lengths of a fence are.
std::vector<Fence> fences_of_square(const Constructions& built, const Land& land, Cell cell, double viewer);

}  // namespace rail::streets
