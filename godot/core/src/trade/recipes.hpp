// A works' recipes written out for its card (railroads.ui.hex_rows).
#pragma once

#include <vector>

#include "kinds.hpp"

namespace rail {

// In the order it makes by them: another recipe it has before its own, as it makes by that first and by
// its own in the time left. None for what is no works.
std::vector<const Recipe*> recipe_chain(BuildingKind kind);

// Each of them as formulas, [{inputs, outputs: [[amount, good]], note, coming}]: what it takes for some
// whole number of units of its good; that with each bonus good it can do without; with all of them; and
// with an input standing in for another, those that open only later too, with what opens them.
List recipe_formulas(BuildingKind kind, const Kinds& kinds, const Boards& boards, int year);

}  // namespace rail
