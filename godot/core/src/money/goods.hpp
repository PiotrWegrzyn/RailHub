// What goods are worth and which of them meet a need (railroads.sim.goods).
#pragma once

#include <vector>

#include "by.hpp"

namespace rail {

double price_of(Good good);    // a unit's market price where its tile makes and is wanted its base
double freight_of(Good good);  // what carrying a unit to a building that takes it earns, at that price

const std::vector<Good>& fits(Need need);        // the goods meeting a need
const std::vector<Good>& handed_out(Need need);  // the same, the most valuable first

bool is_traveller(Good good);  // passengers and mail
bool is_wired(Good good);      // goes by wire alone, so no station holds it and no train carries it

// The first year a kind of building needs something, or 0 for as long as there is any.
int need_year(BuildingKind kind, Need need);
int need_year(Need need);

}  // namespace rail
