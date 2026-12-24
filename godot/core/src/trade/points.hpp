// What buildings are to the towns around them (railroads.sim.ladders).
#pragma once

#include <utility>
#include <vector>

#include "../names.gen.hpp"

namespace rail {

std::pair<Points, int> points_of(BuildingKind kind);  // of its own kind
const std::vector<std::pair<Points, int>>& given_by(BuildingKind kind);  // all it gives, its own first
int place_of(BuildingKind kind);  // among all kinds, as rules that go through them take them
int people_in(BuildingKind kind);          // the population points it gives
double passengers_of(BuildingKind kind);  // it sends a month, as towns count them
double boarders_of(BuildingKind kind);    // and as stations do: only those of its own kind of points

}  // namespace rail
