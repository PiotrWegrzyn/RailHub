// Which of its engine's looks a train wears (railroads.ui.pixel.trains.engine_look): picked by their
// chances from its name, so it keeps its colours.
#pragma once

#include <string>
#include <string_view>
#include <vector>

#include "stock.hpp"

namespace rail {

// 0 for the engine's own look, else its place among the others.
int look_of(const Engine& engine, std::string_view name);
// The names of the looks of an engine but its own.
std::vector<std::string> looks_of(const Engine& engine);

}  // namespace rail
