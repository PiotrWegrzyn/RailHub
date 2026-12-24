// Land is sold in lots: big hexagons laid over the map of a game's place, point up like its cells and numbered by
// axial steps from the one in its middle.
#pragma once

#include <compare>

#include "../value.hpp"

namespace rail {

struct Lot {
    int q = 0, r = 0;
    auto operator<=>(const Lot&) const = default;
};
Value as_value(Lot lot);
Lot lot_from(const Value& read);

// A part of the place's map: its top row and left column there, and how many of each.
struct Window {
    int top = 0, left = 0, rows = 0, cols = 0;
};

}  // namespace rail
