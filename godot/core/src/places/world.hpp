// The real world's heights, waters, deserts and place names, read as a map needs them from the files the Python
// game keeps them in (railroads.mapgen.world_files): squares of the world, and tiles of its heights.
#pragma once

#include <cstdint>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "../building/place_names.hpp"
#include "../land.hpp"
#include "unpack.hpp"

namespace rail::places {

// The folders of the files, told once before any is read: world/ of the repository and src/railroads/maps.
void find_places_in(std::string world, std::string maps);
// A file by its name, "world/index.npz" or "maps/poland-hex.npz", or nothing if there is none.
std::optional<std::string> read_file(const std::string& name);

using Degrees = Land::Degrees;

// A box of the world laid flat (railroads.sim.geo): kilometres run east of its west edge and south of its north one.
struct Bounds {
    Bounds(double west, double east, double south, double north, std::optional<double> mid_lat = std::nullopt);

    double west, east, south, north;
    std::optional<double> mid_lat;  // of the whole map, for a part cut from one
    double km_per_degree_lon;

    double projection_lat() const { return mid_lat.value_or((south + north) / 2); }  // at which it is laid flat
    double width_km() const { return (east - west) * km_per_degree_lon; }
    double height_km() const;
    Point to_km(Degrees at) const;
    Degrees to_degrees(Point km) const;
    Bounds widened(double degrees) const;
};
Value as_value(const Bounds& bounds);
Bounds bounds_from(const Value& read);

// Rings that outline a polygon, or lines; their points are longitudes and latitudes.
struct Shape {
    std::vector<std::vector<Degrees>> parts;
    std::u32string name;
};
struct Shapes {
    std::vector<Shape> ocean, lakes, deserts, rivers;
};
// A stretch of a minor river, and how much land it drains.
struct Reach {
    std::vector<Degrees> line;
    double upland_km2 = 0.0;
};

// Heights of the ground in metres round a place, read between the pixels of its tiles. Pixels run evenly with
// longitude and stretch with latitude (Web Mercator).
class Heights {
public:
    double column(double lon) const;
    double row(double lat) const;
    double at(double column, double row) const;

private:
    friend class World;
    int rows_ = 0, cols_ = 0;
    int first_row_ = 0, first_col_ = 0;
    std::vector<std::int16_t> metres_;
};

class World {
public:
    static const World* found();  // nothing without its files

    // On a place and around it.
    Heights heights(const Bounds& bounds) const;
    Shapes shapes(const Bounds& bounds) const;
    std::vector<Reach> streams(const Bounds& bounds) const;
    // Those stations on a map there may be named after.
    std::vector<Place> places_near(const Bounds& bounds) const;

private:
    using Square = std::pair<int, int>;  // a column and a row
    using Tile = std::vector<std::int16_t>;
    // The shapes of one square, and what number each of its rivers has in the world.
    struct Cut {
        Shapes shapes;
        std::vector<std::int64_t> river_ids;
    };
    // What was read last, for the next piece of land beside.
    template <class T>
    struct Kept {
        std::vector<std::pair<Square, std::shared_ptr<const T>>> last;
        template <class Read>
        std::shared_ptr<const T> get(Square square, Read read);
    };

    World() = default;
    static std::vector<Square> squares_over(const Bounds& bounds);

    std::set<Square> tiles_, shapes_, places_, streams_;
    mutable Kept<Tile> kept_tiles_;
    mutable Kept<Cut> kept_shapes_;
    mutable Kept<std::vector<Reach>> kept_streams_;
};

// The places stations on a land may be named after, as a start has them: none without the world's files.
List names_near(const Land& land);

}  // namespace rail::places
