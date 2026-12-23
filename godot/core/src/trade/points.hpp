// What buildings are to the towns around them (railroads.sim.ladders).
#pragma once

#include <utility>

#include "../names.gen.hpp"

namespace rail {

std::pair<Points, int> points_of(BuildingKind kind);  // of its own kind
int place_of(BuildingKind kind);  // among all kinds, as rules that go through them take them
int people_in(BuildingKind kind);          // the population points it gives
double passengers_of(BuildingKind kind);  // it sends a month

}  // namespace rail
