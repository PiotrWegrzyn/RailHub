#include "world.hpp"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <map>
#include <numbers>
#include <sstream>
#include <unordered_map>

#include "../tables.hpp"

namespace rail::places {

namespace {

const Value& rule(const char* constant) { return table("world_files", constant); }

std::map<std::string, std::string, std::less<>>& folders() {
    static std::map<std::string, std::string, std::less<>> kept;
    return kept;
}

double radians(double degrees) { return degrees * (std::numbers::pi / 180); }

double km_per_degree() {
    static const double KM = table("geo", "KM_PER_DEGREE_LAT").real();
    return KM;
}

int tile_size() {
    static const int SIZE = static_cast<int>(table("terrain_tiles", "TILE_SIZE").integer());
    return SIZE;
}

int tiles_across() {
    static const int TILES = 1 << table("terrain_tiles", "ZOOM").integer();
    return TILES;
}

// Pixels on the map of the whole world, east from 180° W and south from about 85° N.
double world_column(double lon) { return (lon + 180) / 360 * (tile_size() * tiles_across()); }
double world_row(double lat) {
    return (1 - std::asinh(std::tan(radians(lat))) / std::numbers::pi) / 2 * (tile_size() * tiles_across());
}

std::string named_by(std::pair<int, int> square, const char* folder, const char* ending) {
    return "world/" + std::string(folder) + "/" + std::to_string(square.first) + "_" + std::to_string(square.second) + ending;
}

std::string opened(const std::string& name) {
    if (auto found = read_file(name)) return std::move(*found);
    throw Wrong("There is no " + name);
}

std::set<std::pair<int, int>> pairs(const Arrays& index, const char* name) {
    const auto read = index.at(name).numbers<std::int64_t>();
    std::set<std::pair<int, int>> found;
    for (std::size_t i = 0; i + 1 < read.size(); i += 2) found.emplace(static_cast<int>(read[i]), static_cast<int>(read[i + 1]));
    return found;
}

// Points one after another, how far each part of a shape goes in them, and how far each shape in the parts.
std::vector<Shape> shapes_in(const Arrays& file, const std::string& kind) {
    const auto points = file.at(kind + "_points").numbers<double>();
    const auto part_ends = file.at(kind + "_part_ends").numbers<std::size_t>();
    std::vector<Shape> found;
    std::size_t part = 0, point = 0;
    for (const std::size_t end : file.at(kind + "_shape_ends").numbers<std::size_t>()) {
        Shape& shape = found.emplace_back();
        for (; part < end; ++part) {
            std::vector<Degrees>& line = shape.parts.emplace_back();
            for (; point < part_ends[part]; ++point) line.push_back({points[2 * point], points[2 * point + 1]});
        }
    }
    return found;
}

// Every point is so many steps from the one before it, the first of a reach from the middle of the square.
std::vector<Reach> reaches_in(const Arrays& file) {
    static const double STEP = table("streams", "POINT_STEP_DEG").real();
    const auto middle = file.at("middle").numbers<double>(), upland = file.at("upland_km2").numbers<double>();
    const auto moves = file.at("moves").numbers<std::int64_t>(), counts = file.at("counts").numbers<std::int64_t>();
    std::vector<Reach> found;
    auto move = moves.begin();
    for (std::size_t i = 0; i < counts.size(); ++i) {
        Reach& reach = found.emplace_back();
        reach.upland_km2 = upland[i];
        std::int64_t east = 0, north = 0;
        for (std::int64_t left = counts[i]; left > 0; --left) {
            east += *move++;
            north += *move++;
            reach.line.push_back({static_cast<double>(east) * STEP + middle[0], static_cast<double>(north) * STEP + middle[1]});
        }
    }
    return found;
}

template <class T>
void add(std::vector<T>& all, const std::vector<T>& more) {
    all.insert(all.end(), more.begin(), more.end());
}

}  // namespace

void find_places_in(std::string world, std::string maps) {
    folders()["world"] = std::move(world);
    folders()["maps"] = std::move(maps);
}

std::optional<std::string> read_file(const std::string& name) {
    const std::size_t slash = name.find('/');
    const auto folder = folders().find(name.substr(0, slash));
    if (folder == folders().end()) return std::nullopt;
    std::ifstream file(folder->second + name.substr(slash), std::ios::binary);
    if (!file) return std::nullopt;
    std::ostringstream all;
    all << file.rdbuf();
    return std::move(all).str();
}

// ---- where a box lies

Bounds::Bounds(double west, double east, double south, double north, std::optional<double> mid_lat)
    : west(west), east(east), south(south), north(north), mid_lat(mid_lat),
      km_per_degree_lon(km_per_degree() * std::cos(radians(mid_lat.value_or((south + north) / 2)))) {}

double Bounds::height_km() const { return (north - south) * km_per_degree(); }

Point Bounds::to_km(Degrees at) const { return {(at.lon - west) * km_per_degree_lon, (north - at.lat) * km_per_degree()}; }

Degrees Bounds::to_degrees(Point km) const { return {west + km.x / km_per_degree_lon, north - km.y / km_per_degree()}; }

Bounds Bounds::widened(double degrees) const { return {west - degrees, east + degrees, south - degrees, north + degrees, mid_lat}; }

Value as_value(const Bounds& bounds) {
    return Dict{{"west", bounds.west},
                {"east", bounds.east},
                {"south", bounds.south},
                {"north", bounds.north},
                {"mid_lat", bounds.mid_lat ? Value(*bounds.mid_lat) : Value()}};
}

Bounds bounds_from(const Value& read) {
    const Value* middle = read.find("mid_lat");
    return {read["west"].real(), read["east"].real(), read["south"].real(), read["north"].real(),
            middle ? std::optional(middle->real()) : std::nullopt};
}

Value as_value(const Place& place) { return List{place.name, place.lon, place.lat, place.people}; }

// ---- heights

double Heights::column(double lon) const { return world_column(lon) - first_col_ - 0.5; }
double Heights::row(double lat) const { return world_row(lat) - first_row_ - 0.5; }

double Heights::at(double column, double row) const {
    row = std::clamp(row, 0.0, rows_ - 1.0);
    column = std::clamp(column, 0.0, cols_ - 1.0);
    const int above = std::min(static_cast<int>(row), rows_ - 2), left = std::min(static_cast<int>(column), cols_ - 2);
    const double down = row - above, across = column - left;
    const std::int16_t* here = &metres_[static_cast<std::size_t>(above) * static_cast<std::size_t>(cols_) + static_cast<std::size_t>(left)];
    const double top = here[0] * (1 - across) + here[1] * across;
    const double bottom = here[cols_] * (1 - across) + here[cols_ + 1] * across;
    return top * (1 - down) + bottom * down;
}

// ---- the files

const World* World::found() {
    static std::optional<World> kept;
    if (!kept)
        if (const auto file = read_file("world/" + rule("INDEX_FILE").text())) {
            const Arrays index = arrays_in(*file);
            kept = World();
            kept->tiles_ = pairs(index, "tiles");
            kept->shapes_ = pairs(index, "shapes");
            kept->places_ = pairs(index, "places");
            kept->streams_ = pairs(index, "streams");
        }
    return kept ? &*kept : nullptr;
}

template <class T>
template <class Read>
std::shared_ptr<const T> World::Kept<T>::get(Square square, Read read) {
    static constexpr std::size_t MOST = 12;
    auto held = std::ranges::find(last, square, [](const auto& one) { return one.first; });
    if (held == last.end()) {
        if (last.size() == MOST) last.pop_back();
        held = last.emplace(last.end(), square, std::make_shared<const T>(read()));
    }
    std::rotate(last.begin(), held, held + 1);
    return last.front().second;
}

std::vector<World::Square> World::squares_over(const Bounds& bounds) {
    static const double SIDE = rule("SQUARE_DEG").real();
    static const int COLUMNS = static_cast<int>(360 / SIDE), ROWS = static_cast<int>(180 / SIDE);
    const auto column = [](double lon) { return static_cast<int>(std::floor((lon + 180.0) / SIDE)); };
    const auto row = [](double lat) { return static_cast<int>(std::floor((90.0 - lat) / SIDE)); };
    std::vector<Square> found;
    for (int down = std::max(row(bounds.north), 0); down <= std::min(row(bounds.south), ROWS - 1); ++down)
        for (int across = std::max(column(bounds.west), 0); across <= std::min(column(bounds.east), COLUMNS - 1); ++across)
            found.emplace_back(across, down);
    return found;
}

Heights World::heights(const Bounds& bounds) const {
    static const auto MARGIN = static_cast<double>(table("terrain_tiles", "elevation_from_tiles")["margin_px"].integer());
    static const auto OPEN_SEA = static_cast<std::int16_t>(table("terrain_tiles", "OPEN_SEA_M").integer());
    const int size = tile_size(), around = tiles_across();
    const auto tile = [&](double pixel) { return static_cast<int>(std::floor(pixel / size)); };
    const int west = tile(world_column(bounds.west) - MARGIN), east = tile(world_column(bounds.east) + MARGIN);
    const int north = std::max(0, tile(world_row(bounds.north) - MARGIN));
    const int south = std::min(around - 1, tile(world_row(bounds.south) + MARGIN));
    Heights found;
    found.rows_ = (south - north + 1) * size;
    found.cols_ = (east - west + 1) * size;
    found.first_row_ = north * size;
    found.first_col_ = west * size;
    found.metres_.assign(static_cast<std::size_t>(found.rows_) * static_cast<std::size_t>(found.cols_), OPEN_SEA);
    for (int y = north; y <= south; ++y)
        for (int x = west; x <= east; ++x) {
            const Square there = {(x % around + around) % around, y};
            if (!tiles_.contains(there)) continue;
            const auto held = kept_tiles_.get(there, [&] {
                const std::string metres = inflated(opened(named_by(there, "elevation", ".bin")));
                return Array{'i', sizeof(std::int16_t), {}, metres}.numbers<std::int16_t>();
            });
            for (int row = 0; row < size; ++row)
                std::copy_n(held->begin() + row * size, size,
                            found.metres_.begin() + static_cast<std::ptrdiff_t>((y - north) * size + row) * found.cols_ + (x - west) * size);
        }
    return found;
}

Shapes World::shapes(const Bounds& bounds) const {
    static const double MARGIN = rule("SHAPES_MARGIN_DEG").real();
    Shapes found;
    std::unordered_map<std::int64_t, std::size_t> rivers;  // a river in several squares is taken once
    for (const Square square : squares_over(bounds.widened(MARGIN))) {
        if (!shapes_.contains(square)) continue;
        const auto cut = kept_shapes_.get(square, [&] {
            const Arrays file = arrays_in(opened(named_by(square, "shapes", ".npz")));
            Cut read = {{shapes_in(file, "ocean"), shapes_in(file, "lakes"), shapes_in(file, "deserts"), shapes_in(file, "rivers")},
                        file.at("river_ids").numbers<std::int64_t>()};
            const auto names = file.at("river_names").texts();
            for (std::size_t i = 0; i < names.size(); ++i) read.shapes.rivers[i].name = names[i];
            return read;
        });
        add(found.ocean, cut->shapes.ocean);
        add(found.lakes, cut->shapes.lakes);
        add(found.deserts, cut->shapes.deserts);
        for (std::size_t i = 0; i < cut->river_ids.size(); ++i)
            if (rivers.try_emplace(cut->river_ids[i], found.rivers.size()).second) found.rivers.push_back(cut->shapes.rivers[i]);
    }
    return found;
}

std::vector<Reach> World::streams(const Bounds& bounds) const {
    static const double MARGIN = rule("SHAPES_MARGIN_DEG").real();
    std::vector<Reach> found;
    for (const Square square : squares_over(bounds.widened(MARGIN)))
        if (streams_.contains(square))
            add(found, *kept_streams_.get(square, [&] { return reaches_in(arrays_in(opened(named_by(square, "streams", ".npz")))); }));
    return found;
}

std::vector<Place> World::places_near(const Bounds& bounds) const {
    static const double MARGIN = table("places", "MARGIN_DEG").real();
    const Bounds wide = bounds.widened(MARGIN);
    std::vector<Place> found;
    for (const Square square : squares_over(wide)) {
        if (!places_.contains(square)) continue;
        const Arrays file = arrays_in(opened(named_by(square, "places", ".npz")));
        const std::string& names = file.at("names").bytes;
        const auto lons = file.at("lon").numbers<double>(), lats = file.at("lat").numbers<double>();
        const auto people = file.at("population").numbers<double>();
        const auto ends = file.at("ends").numbers<std::size_t>();
        for (std::size_t i = 0, from = 0; i < ends.size(); from = ends[i++])
            if (lons[i] >= wide.west && lons[i] <= wide.east && lats[i] >= wide.south && lats[i] <= wide.north)
                found.push_back({names.substr(from, ends[i] - from), lons[i], lats[i], people[i]});
    }
    return found;
}

List names_near(const Land& land) {
    const World* world = World::found();
    return world == nullptr ? List() : listed(world->places_near(bounds_from(land.bounds)), [](const Place& one) {
        return Value(List{one.name, one.lon, one.lat, one.people});
    });
}

}  // namespace rail::places
