// Picks where in the world a random place lies: mostly land, away from the poles (railroads.mapgen.start).
#include <algorithm>
#include <cmath>
#include <numbers>

#include "../growth/luck.hpp"
#include "../tables.hpp"
#include "area.hpp"
#include "place_map.hpp"

namespace rail::places {

namespace {

// How much of each part of the world is land, from 0 to 255: rows from the north pole, columns from 180° W
// (railroads.mapgen.world).
class WorldLand {
public:
    WorldLand() {
        const auto file = read_file("maps/world-land.npz");
        if (!file) throw Wrong("There is no map of the world's land");
        const Array read = arrays_in(*file).at("land");
        rows_ = static_cast<int>(read.shape.at(0));
        cols_ = static_cast<int>(read.shape.at(1));
        land_ = read.numbers<std::uint8_t>();
    }

    double share(const Bounds& bounds) const {
        static const double STEP_KM = table("world", "LAND_CHECK_KM_PER_CELL").real();
        const auto grid = Grid::covering("square", bounds.width_km(), bounds.height_km(), STEP_KM);
        const Area area(bounds, *grid);
        double sum = 0.0;
        for (int flat = 0; flat < grid->count(); ++flat) sum += at(area.in_world(grid->centre(grid->cell(flat))));
        return sum / grid->count() / 255;
    }

private:
    std::uint8_t at(Degrees point) const {
        const double wide = 360.0 / cols_;
        const int row = std::clamp(static_cast<int>((90.0 - point.lat) / wide), 0, rows_ - 1);
        const int col = std::clamp(static_cast<int>((point.lon + 180.0) / wide), 0, cols_ - 1);
        return land_[static_cast<std::size_t>(row * cols_ + col)];
    }

    int rows_ = 0, cols_ = 0;
    std::vector<std::uint8_t> land_;
};

// numpy's uniform, which its build for Apple's chips does in one step.
double between(Luck& luck, double low, double high) { return std::fma(high - low, luck.next(), low); }

}  // namespace

Bounds random_place(std::int64_t seed) {
    static const WorldLand LAND;
    static const Bounds REGION = bounds_from(table("newgame", "START_REGION"));
    static const double LEAST_LAND = table("newgame", "START_REGION")["min_land_share"].real();
    static const double WIDTH_KM = table("newgame", "MAP_WIDTH_KM").real(), HEIGHT_KM = table("newgame", "MAP_HEIGHT_KM").real();
    static const auto TRIES = table("start", "pick_start_bounds")["attempts"].integer();
    static const double KM = table("geo", "KM_PER_DEGREE_LAT").real();
    constexpr double DEGREE = std::numbers::pi / 180;
    Luck luck(static_cast<std::uint32_t>(seed));
    // As often on every part of the globe, not more often far north, where degrees lie close together.
    const double low = std::sin(REGION.south * DEGREE), high = std::sin(REGION.north * DEGREE);
    const double high_half = HEIGHT_KM / 2 / KM;
    for (auto left = TRIES; left > 0; --left) {
        const double lat = std::asin(between(luck, low, high)) * (180 / std::numbers::pi);
        const double lon = between(luck, REGION.west, REGION.east);
        const double wide_half = WIDTH_KM / 2 / (KM * std::cos(lat * DEGREE));
        const Bounds found = {lon - wide_half, lon + wide_half, lat - high_half, lat + high_half};
        const bool inside = found.west >= REGION.west && found.east <= REGION.east && found.south >= REGION.south && found.north <= REGION.north;
        if (inside && LAND.share(found) >= LEAST_LAND) return found;
    }
    throw Wrong("No place in the world has land enough");
}

}  // namespace rail::places
