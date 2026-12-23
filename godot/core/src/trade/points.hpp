// What buildings are to the towns around them (railroads.sim.ladders).
#pragma once

#include "../names.gen.hpp"

namespace rail {

int people_in(BuildingKind kind);          // the population points it gives
double passengers_of(BuildingKind kind);  // it sends a month

}  // namespace rail
