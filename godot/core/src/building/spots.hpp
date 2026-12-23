// Where each building stands inside its cell: which of its sixths it takes, so that neighbours never
// run into each other, half-cell works keep to a half no track runs into, and track keeps its way.
#pragma once

#include <string>
#include <vector>

#include "../constructions.hpp"

namespace rail {

struct Taken {
    std::vector<int> sixths;  // by the edges they face; none for track
    std::string layout;       // how a building taking half the cell lies on its half, else ""
};
// For each thing standing in the cell, in order.
std::vector<Taken> laid_out(const Constructions& built, const Land& land, Cell cell);

struct Spot {
    Building building;
    Point at;            // in cell units on the map
    double facing = 0.0;  // the angle, in radians, from the cell's middle to the middle of what it takes
    int look = 0;        // a number that picks its look
    std::string layout;
};
std::vector<Spot> spots(const Constructions& built, const Land& land, Cell cell);

}  // namespace rail
