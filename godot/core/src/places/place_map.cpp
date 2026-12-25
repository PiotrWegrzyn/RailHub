#include "place_map.hpp"

#include <algorithm>

#include "../tables.hpp"

namespace rail::places {

namespace {

int rule(const char* constant) { return static_cast<int>(table("place_map", constant).integer()); }

// The grid the baked maps have.
constexpr const char* BAKED = "hex";

Value grid_of(const Grid& like, int rows, int cols) {
    return Dict{{"kind", like.kind()}, {"rows", rows}, {"cols", cols}, {"km_per_cell", like.km_per_cell()}};
}

template <class T>
Value packed(const std::vector<T>& layer) {
    return Ints(layer.begin(), layer.end());
}

Land land_from(const std::string& name, Value grid, const Bounds& bounds, const Layers& layers) {
    return Land(Dict{{"name", name},
                     {"grid", std::move(grid)},
                     {"bounds", as_value(bounds)},
                     {"layers", Dict{{"terrain", packed(layers.terrain)},
                                     {"vegetation", packed(layers.vegetation)},
                                     {"temperature", packed(layers.temperature)},
                                     {"height_m", packed(layers.height_m)},
                                     {"relief", packed(layers.relief)},
                                     {"stream", packed(layers.stream)}}}});
}

Layers sea(Window window) {
    const auto cells = static_cast<std::size_t>(window.rows * window.cols);
    const auto all = [&](auto what) { return std::vector<std::uint8_t>(cells, static_cast<std::uint8_t>(what)); };
    return {all(Terrain::SEA), all(Vegetation::BARREN), all(Temperature::NORMAL), all(Relief::FLAT), all(0), std::vector<std::int16_t>(cells, 0)};
}

// What two windows have in common; none of it has no rows or no columns.
Window shared(Window one, Window other) {
    const int top = std::max(one.top, other.top), left = std::max(one.left, other.left);
    const int bottom = std::min(one.top + one.rows, other.top + other.rows), right = std::min(one.left + one.cols, other.left + other.cols);
    return {top, left, std::max(bottom - top, 0), std::max(right - left, 0)};
}

// Lays the land of one window over that of another where they meet.
template <class From>
void lay(const From& from, Window held, Layers& onto, Window window) {
    const Window both = shared(held, window);
    const auto place = [](Window in, int row, int col) { return static_cast<std::ptrdiff_t>(row - in.top) * in.cols + col - in.left; };
    const auto copy = [&](const auto& layer, auto& into) {
        for (int row = both.top; row < both.top + both.rows; ++row)
            std::copy_n(layer.begin() + place(held, row, both.left), both.cols, into.begin() + place(window, row, both.left));
    };
    copy(from.terrain, onto.terrain);
    copy(from.vegetation, onto.vegetation);
    copy(from.temperature, onto.temperature);
    copy(from.relief, onto.relief);
    copy(from.stream, onto.stream);
    copy(from.height_m, onto.height_m);
}

Land baked(const std::string& key, const std::string& kind, const World* world) {
    const auto file = read_file("maps/" + key + "-" + BAKED + ".npz");
    if (!file) throw Wrong("There is no map " + key);
    const Arrays arrays = arrays_in(*file);
    const std::u32string letters = arrays.at("meta").texts().at(0);  // JSON, with no other letters than ASCII has
    const Value about = read_json(std::string(letters.begin(), letters.end()));
    // No map is baked on another grid: the same place is made anew from the world, by the rules the baked one was.
    if (kind != BAKED) {
        if (world == nullptr) throw Wrong("There are no files of the world to make " + key + " from on a grid of kind " + kind);
        const Bounds bounds = bounds_from(about["bounds"]);
        const auto grid = Grid::covering(kind, bounds.width_km(), bounds.height_km(), about["km_per_cell"].real());
        return land_from(about["name"].text(), grid->start(), bounds, made(*world, bounds, *grid, table("maps", "BAKE_SEED").integer()));
    }
    const auto layer = [&](const char* name) { return arrays.at(name).numbers<std::uint8_t>(); };
    const Layers layers = {layer("terrain"), layer("vegetation"), layer("temperature"), layer("relief"), layer("stream"),
                           arrays.at("height_m").numbers<std::int16_t>()};
    const std::vector<std::size_t>& shape = arrays.at("terrain").shape;
    return land_from(about["name"].text(),
                     Dict{{"kind", about["grid"]}, {"rows", shape.at(0)}, {"cols", shape.at(1)}, {"km_per_cell", about["km_per_cell"]}},
                     bounds_from(about["bounds"]), layers);
}

Land random(const World& world, std::int64_t seed, const std::string& kind) {
    const Bounds bounds = random_place(seed);
    const auto grid = Grid::covering(kind, bounds.width_km(), bounds.height_km(), table("grids", "KM_PER_CELL").real());
    return land_from("Seed " + std::to_string(seed), grid->start(), bounds, made(world, bounds, *grid, seed));
}

}  // namespace

const Value& start_map(const std::string& key) {
    const List& maps = table("maps", "START_MAPS").list();
    const auto found = std::ranges::find(maps, key, [](const Value& one) { return one["key"].text(); });
    if (found == maps.end()) throw Wrong("There is no start map " + key);
    return *found;
}

std::shared_ptr<const PlaceMap> place_map(const std::string& map, std::int64_t seed, const std::string& kind) {
    static std::string last;
    static std::shared_ptr<const PlaceMap> kept;
    const std::string name = (map == ANYWHERE ? map + " " + std::to_string(seed) : map) + " " + kind;
    if (kept && name == last) return kept;
    const World* world = World::found();
    if (map == TUTORIAL) {
        kept = std::make_shared<PlaceMap>(Land(table("tutorial", "PLACE")));
    } else if (map != ANYWHERE) {
        kept = std::make_shared<PlaceMap>(baked(map, kind, world), world, table("maps", "BAKE_SEED").integer());
    } else {
        if (world == nullptr) throw Wrong("There are no files of the world to make a place from");
        kept = std::make_shared<PlaceMap>(random(*world, seed, kind), world, seed);
    }
    last = name;
    return kept;
}

Bounds PlaceMap::bounds_of(Window window) const {
    const Bounds place = bounds_from(middle_.bounds);
    const Grid& grid = middle_.grid();
    const double km = grid.km_per_cell(), step = grid.centre({1, 0}).y - grid.centre({0, 0}).y;
    const Point from = {window.left * km, window.top * step * km};
    const Degrees first = place.to_degrees(from);
    const Degrees last = place.to_degrees({from.x + window.cols * km, from.y + window.rows * step * km});
    return {first.lon, last.lon, last.lat, first.lat, place.projection_lat()};
}

Land PlaceMap::window(Window window) const {
    static const int SIDE = rule("PIECE");
    if (window.top & 1) throw Wrong("A window must start on an even row, not " + std::to_string(window.top));
    const auto net = [](int at) { return (at >= 0 ? at : at - SIDE + 1) / SIDE; };
    const Window own = {0, 0, middle_.grid().rows(), middle_.grid().cols()};
    Layers found = sea(window);
    for (int row = net(window.top); row <= net(window.top + window.rows - 1); ++row)
        for (int col = net(window.left); col <= net(window.left + window.cols - 1); ++col) {
            const Window held = {row * SIDE, col * SIDE, SIDE, SIDE}, wanted = shared(held, window), known = shared(wanted, own);
            if (known.rows == wanted.rows && known.cols == wanted.cols) continue;
            if (const Layers* there = piece({row, col})) lay(*there, held, found, window);
        }
    lay(middle_, own, found, window);
    return land_from(middle_.name, grid_of(middle_.grid(), window.rows, window.cols), bounds_of(window), found);
}

const Layers* PlaceMap::piece(Piece at) const {
    if (world_ == nullptr) return nullptr;
    auto held = pieces_.find(at);
    if (held == pieces_.end()) held = pieces_.emplace(at, make(at)).first;
    return held->second ? &*held->second : nullptr;
}

// Made with a margin round it, which is cut off again: what the cells beside a cell decide joins up then.
std::optional<Layers> PlaceMap::make(Piece at) const {
    static const int SIDE = rule("PIECE"), MARGIN = rule("MARGIN");
    static const double RIVERS_KM = table("place_map", "RIVER_MARGIN_KM").real();
    static const double LOWEST = table("world_files", "LOWEST_LAT").real(), HIGHEST = table("world_files", "HIGHEST_LAT").real();
    const Window held = {at.first * SIDE, at.second * SIDE, SIDE, SIDE};
    const Window wide = {held.top - MARGIN, held.left - MARGIN, SIDE + 2 * MARGIN, SIDE + 2 * MARGIN};
    const Bounds bounds = bounds_of(wide);
    if (bounds.south < LOWEST || bounds.north > HIGHEST) return std::nullopt;
    if (!forests_from_) forests_from_ = forests_from(middle_.grid(), middle_.terrain, seed_);
    const auto grid = Grid::made(grid_of(middle_.grid(), wide.rows, wide.cols));
    const Point origin = {static_cast<double>(wide.left), wide.top * grid->row_step()};
    Layers found = sea(held);
    lay(made(*world_, bounds, *grid, seed_, Beside{origin, *forests_from_, RIVERS_KM}), wide, found, held);
    return found;
}

}  // namespace rail::places
