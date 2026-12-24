// The random numbers of the map's looks (railroads.ui.pixel.noise): always the same for the same place, so
// that what stands in a town stays as it is, and the ones the Python game has.
#pragma once

#include <cstdint>

namespace rail::streets {

// A number from 0 up to 1 for each pair of whole numbers, another one for each seed.
double table_hash(std::int64_t a, std::int64_t b, std::int64_t seed);

}  // namespace rail::streets
