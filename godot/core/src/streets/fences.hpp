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
    int on_track = 0;  // 1 if its first end lies on the bed of track, 2 its second, 3 both
};

std::vector<Fence> fences_of(const Constructions& built, const Land& land, const Rails& rails, Cell cell, double viewer);

}  // namespace rail::streets
