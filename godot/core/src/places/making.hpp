// Makes the land of a map from the world's data, a layer at a time, each by those made before it
// (railroads.mapgen.strategies and railroads.mapgen.streams).
#pragma once

#include <cstdint>
#include <optional>
#include <vector>

#include "world.hpp"

namespace rail::places {

// The layers of a map as Land has them, a number for each cell.
struct Layers {
    std::vector<std::uint8_t> terrain, vegetation, temperature, relief, stream;
    std::vector<std::int16_t> height_m;
};

// What a piece takes from the map it is made beside, so that it joins up with the land around it.
struct Beside {
    Point origin;                  // where it begins on the plane of that map
    double forests_from = 0.0;     // the noise forests start at there
    double river_margin_km = 0.0;  // how far round the piece a river is measured, to tell whether it is long enough
};

Layers made(const World& world, const Bounds& bounds, const Grid& grid, std::int64_t seed,
            const std::optional<Beside>& beside = std::nullopt);

// The noise forests start at on a map, so that they take their share of its land.
double forests_from(const Grid& grid, const std::vector<std::uint8_t>& terrain, std::int64_t seed);

}  // namespace rail::places
