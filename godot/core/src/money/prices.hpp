// What building a railway, keeping it and running trains cost (railroads.sim.finance).
#pragma once

#include <vector>

#include "../constructions.hpp"

namespace rail {

double era_price(double price, int era);  // what was priced for the second era, in this one
double station_price(int era);
double level_price(int level, int era);  // building a station for the first, raising it to it for others
double storage_price(int upgrades, int era);  // the next upgrade after this many
// `fine` is how many pieces go into the length of a cell: more than one where track lies on small squares.
double track_price(const Track& piece, const Ground& ground, int fine = 1);

double station_upkeep(int level, int era);  // a month
double track_upkeep(const std::vector<Track>& pieces, int fine = 1);  // a month: each cell once, for its dearest piece
double crew_wage(int era);  // each of a crew, a month
// What a car holding this much costs each time a train leaves a stop with it.
double car_trip_price(double places, int generation);

// How many beams a piece's maglev guideway has, none where it has no guideway.
int guideway_beams(const Track& piece);

}  // namespace rail
