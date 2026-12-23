// A whole land as whoever draws it asks for it: its layers, where every cell's middle lies, the shape of a
// cell and which cells meet at its corners and edges.
#pragma once

#include "land.hpp"

namespace rail {

// The middles of the cells are x and y in cell units from `origin`, row by row; corners, edge normals, track
// points and the steps to the cells beyond them are from a cell's middle.
Dict drawn(const Land& land, Point origin = {});

}  // namespace rail
