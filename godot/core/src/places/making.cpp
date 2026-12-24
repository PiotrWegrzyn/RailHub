#include "making.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <numbers>
#include <span>
#include <utility>

#include "../sums.hpp"
#include "../tables.hpp"
#include "area.hpp"

namespace rail::places {

namespace {

const Value& defaults(const char* of) { return table("strategies", of); }

template <class E>
constexpr std::uint8_t as_mark(E one) {
    return static_cast<std::uint8_t>(one);
}
constexpr std::uint8_t LAND = as_mark(Terrain::LAND), RIVER = as_mark(Terrain::RIVER);

std::size_t cells(const Grid& grid) { return static_cast<std::size_t>(grid.count()); }

// The cells beside each cell, in the order of the grid's edges; off the map, the cell itself.
class Neighbours {
public:
    explicit Neighbours(const Grid& grid) : edges_(grid.edge_normals().size()) {
        for (int flat = 0; flat < grid.count(); ++flat)
            for (int point = 0; point < grid.track_point_count(); point += 2) {
                const Cell near = grid.track_exit(grid.cell(flat), point).cell;
                near_.push_back(grid.contains(near) ? grid.flat(near) : flat);
            }
    }

    std::span<const int> of(std::size_t flat) const { return {near_.data() + flat * edges_, edges_}; }

    // These cells and all at most so many steps from one of them.
    Marks around(Marks marked, int steps) const {
        for (; steps > 0; --steps) {
            const Marks before = marked;
            for (std::size_t flat = 0; flat < marked.size(); ++flat)
                for (const int near : of(flat)) marked[flat] |= before[static_cast<std::size_t>(near)];
        }
        return marked;
    }

private:
    std::size_t edges_;
    std::vector<int> near_;
};

// ---- heights

std::vector<std::int16_t> mean_heights(const Area& area, const Heights& heights) {
    const Grid& grid = area.grid();
    const std::size_t each = area.points_in_a_cell();
    std::vector<double> metres(cells(grid) * each);
    for (const Area::Line& line : area.lines()) {
        const double row = heights.row(area.in_world({0.0, line.y}).lat);
        for (int col = 0; col < grid.cols(); ++col) {
            const Cell cell = {line.row, col};
            const double middle = grid.centre(cell).x;
            double* points = &metres[static_cast<std::size_t>(grid.flat(cell)) * each + line.first];
            for (const double across : line.across)
                *points++ = heights.at(heights.column(area.in_world({middle + across, line.y}).lon), row);
        }
    }
    std::vector<std::int16_t> found;
    for (std::size_t flat = 0; flat < cells(grid); ++flat)
        found.push_back(static_cast<std::int16_t>(whole(numpy_sum(&metres[flat * each], each) / static_cast<double>(each))));
    return found;
}

// ---- water

// A river is all the lines of its name together, and small ones are left out.
Marks big_rivers(const Area& area, const std::vector<Shape>& rivers, double margin_km) {
    static const double LEAST_KM = table("presets", "MIN_RIVER_KM").real();
    std::vector<std::vector<const Shape*>> all;
    std::map<std::u32string, std::size_t> by_name;
    for (const Shape& river : rivers) {
        const std::size_t place = river.name.empty() ? all.size() : by_name.try_emplace(river.name, all.size()).first->second;
        if (place == all.size()) all.emplace_back();
        all[place].push_back(&river);
    }
    const Grid& grid = area.grid();
    Marks found(cells(grid), 0);
    for (const auto& river : all) {
        if (area.length_km(river, margin_km) < LEAST_KM) continue;
        for (const Shape* shape : river)
            for (const std::vector<Degrees>& line : shape->parts)
                for (const Point at : area.along(line))
                    if (const Cell cell = grid.cell_at(at.x, at.y); grid.contains(cell)) found[static_cast<std::size_t>(grid.flat(cell))] = 1;
    }
    return found;
}

Marks terrain_of(const Area& area, const Shapes& shapes, double river_margin_km) {
    static const double LEAST = defaults("WaterFromShapes")["min_cover"].real();
    const Marks sea = area.covered(shapes.ocean, LEAST), lake = area.covered(shapes.lakes, LEAST);
    Marks found = big_rivers(area, shapes.rivers, river_margin_km);
    for (std::size_t flat = 0; flat < found.size(); ++flat)
        found[flat] = as_mark(sea[flat] ? Terrain::SEA : lake[flat] ? Terrain::LAKE : found[flat] ? Terrain::RIVER : Terrain::LAND);
    return found;
}

// ---- minor rivers

// The edge of a cell that leads the straightest to another one.
std::size_t edge_towards(const Grid& grid, Cell from, Cell to) {
    const Point here = grid.centre(from), there = grid.centre(to);
    const auto along = [&](const Point& normal) { return (there.x - here.x) * normal.x + (there.y - here.y) * normal.y; };
    return static_cast<std::size_t>(std::ranges::max_element(grid.edge_normals(), {}, along) - grid.edge_normals().begin());
}

// Links each cell a reach passes to the next one, both ways.
void trace(const Area& area, const Reach& reach, Marks& links) {
    const Grid& grid = area.grid();
    const std::size_t edges = grid.edge_normals().size();
    const auto link = [&](Cell cell, std::size_t edge) {
        if (grid.contains(cell)) links[static_cast<std::size_t>(grid.flat(cell))] |= static_cast<std::uint8_t>(1 << edge);
    };
    std::optional<Cell> last;
    for (const Point at : area.along(reach.line)) {
        const Cell here = grid.cell_at(at.x, at.y);
        if (last && *last != here) {
            const std::size_t edge = edge_towards(grid, *last, here);
            link(*last, edge);
            link(here, (edge + edges / 2) % edges);
        }
        last = here;
    }
}

// Cuts the links to cells with neither a stream nor water.
void cut_loose_ends(Marks& links, const Marks& terrain, const Neighbours& neighbours) {
    Marks wet(links.size());
    for (std::size_t flat = 0; flat < links.size(); ++flat) wet[flat] = links[flat] != 0 || terrain[flat] != LAND;
    for (std::size_t flat = 0; flat < links.size(); ++flat) {
        const auto beside = neighbours.of(flat);
        for (std::size_t edge = 0; edge < beside.size(); ++edge) {
            const auto near = static_cast<std::size_t>(beside[edge]);
            if (near == flat || !wet[near]) links[flat] &= static_cast<std::uint8_t>(~(1 << edge));
        }
    }
}

// Takes away the pieces that mostly run beside a river: they are its own wiggles.
void drop_wiggles(Marks& links, const Marks& river, const Neighbours& neighbours) {
    const Marks by_river = neighbours.around(river, 1);
    Marks seen(links.size(), 0);
    for (std::size_t start = 0; start < links.size(); ++start) {
        if (!links[start] || seen[start]) continue;
        std::vector<std::size_t> piece = {start};
        seen[start] = 1;
        std::size_t beside = 0;
        for (std::size_t i = 0; i < piece.size(); ++i) {
            beside += by_river[piece[i]];
            for (const int near : neighbours.of(piece[i])) {
                const auto flat = static_cast<std::size_t>(near);
                if (links[flat] && !std::exchange(seen[flat], 1)) piece.push_back(flat);
            }
        }
        if (beside * 2 >= piece.size())
            for (const std::size_t flat : piece) links[flat] = 0;
    }
}

Marks streams_of(const Area& area, const std::vector<Reach>& reaches, const Marks& terrain, const Neighbours& neighbours) {
    static const double LEAST = table("streams", "MIN_STREAM_KM2").real(), BIG = table("streams", "BIG_STREAM_KM2").real();
    static const int GAP = static_cast<int>(table("streams", "BIG_STREAM_GAP").integer());
    Marks links(terrain.size(), 0), big = links, river = links;
    for (const Reach& reach : reaches)
        if (reach.upland_km2 >= LEAST) trace(area, reach, reach.upland_km2 >= BIG ? big : links);
    for (std::size_t flat = 0; flat < river.size(); ++flat) river[flat] = terrain[flat] == RIVER;
    // A big one close to a river is that river.
    const Marks close = neighbours.around(river, GAP);
    for (std::size_t flat = 0; flat < links.size(); ++flat)
        links[flat] = terrain[flat] != LAND ? 0 : close[flat] ? links[flat] : links[flat] | big[flat];
    cut_loose_ends(links, terrain, neighbours);
    drop_wiggles(links, river, neighbours);
    cut_loose_ends(links, terrain, neighbours);
    return links;
}

// ---- hills and mountains

Marks relief_of(const Grid& grid, const std::vector<std::int16_t>& height_m, const Marks& terrain, const Neighbours& neighbours) {
    static const double HILLS = defaults("ReliefFromSlopes")["hills_from_pct"].real();
    static const double MOUNTAINS = defaults("ReliefFromSlopes")["mountains_from_pct"].real();
    const auto above_sea = [&](std::size_t flat) { return std::max<int>(height_m[flat], 0); };
    Marks steep(terrain.size(), as_mark(Relief::FLAT)), found = steep;
    for (std::size_t flat = 0; flat < steep.size(); ++flat) {
        if (terrain[flat] != LAND) continue;
        int climb = 0;
        for (const int near : neighbours.of(flat)) climb = std::max(climb, std::abs(above_sea(static_cast<std::size_t>(near)) - above_sea(flat)));
        const double percent = climb / (grid.km_per_cell() * 10);
        steep[flat] = as_mark(percent >= MOUNTAINS ? Relief::MOUNTAINS : percent >= HILLS ? Relief::HILLS : Relief::FLAT);
    }
    // The middle one of each cell and those beside it, so that no lone one stands out.
    for (std::size_t flat = 0; flat < found.size(); ++flat) {
        if (terrain[flat] != LAND) continue;
        Marks around = {steep[flat]};
        for (const int near : neighbours.of(flat)) around.push_back(steep[static_cast<std::size_t>(near)]);
        const auto middle = around.begin() + static_cast<std::ptrdiff_t>(around.size() / 2);
        std::ranges::nth_element(around, middle);
        found[flat] = *middle;
    }
    return found;
}

// ---- how warm it is

// The mean of a year, by how far north a cell lies and how high (railroads.mapgen.strategies.Climate).
std::vector<double> yearly_means(const Area& area, const std::vector<std::int16_t>& height_m) {
    static const Value& CLIMATE = defaults("TemperatureFromClimate")["climate"];
    static const double EQUATOR = CLIMATE["equator_c"].real(), POLE = CLIMATE["pole_c"].real(), UP = CLIMATE["colder_per_km_up_c"].real();
    std::vector<double> found;
    for (int row = 0; row < area.grid().rows(); ++row) {
        const double lat = area.in_world(area.grid().centre({row, 0})).lat;
        const double at_sea = POLE + (EQUATOR - POLE) * std::cos(lat * (std::numbers::pi / 180));
        for (int col = 0; col < area.grid().cols(); ++col) found.push_back(at_sea - UP * std::max<int>(height_m[found.size()], 0) / 1000);
    }
    return found;
}

Marks temperature_of(const std::vector<double>& means, const Marks& desert) {
    static const Value& RULES = defaults("TemperatureFromClimate");
    static const double COLD = RULES["cold_below_c"].real(), HOT = RULES["hot_above_c"].real(), WARMING = RULES["desert_warming_c"].real();
    Marks found;
    for (std::size_t flat = 0; flat < means.size(); ++flat) {
        const double felt = means[flat] + WARMING * desert[flat];
        found.push_back(as_mark(felt < COLD ? Temperature::COLD : felt > HOT ? Temperature::HOT : Temperature::NORMAL));
    }
    return found;
}

// ---- woods (railroads.mapgen.noise)

// A number from 0 to 1 for each whole point, always the same.
double lattice(std::int64_t x, std::int64_t y, std::int64_t seed) {
    std::uint64_t mixed = static_cast<std::uint64_t>(x) * 0x9E3779B97F4A7C15u ^ static_cast<std::uint64_t>(y) * 0xC2B2AE3D27D4EB4Fu ^
                          static_cast<std::uint64_t>(seed) * 0x165667B19E3779F9u;
    mixed ^= mixed >> 31;
    mixed *= 0xBF58476D1CE4E5B9u;
    mixed ^= mixed >> 29;
    return static_cast<double>(mixed >> 11) * 0x1p-53;
}

// Smooth between the whole points.
double smooth_noise(Point at, std::int64_t seed) {
    const auto x = static_cast<std::int64_t>(std::floor(at.x)), y = static_cast<std::int64_t>(std::floor(at.y));
    const auto eased = [](double part) { return part * part * (3 - 2 * part); };
    const double across = eased(at.x - static_cast<double>(x)), down = eased(at.y - static_cast<double>(y));
    const double top = lattice(x, y, seed) * (1 - across) + lattice(x + 1, y, seed) * across;
    const double bottom = lattice(x, y + 1, seed) * (1 - across) + lattice(x + 1, y + 1, seed) * across;
    return top * (1 - down) + bottom * down;
}

// Forests grow where it is high: blobs with finer and fainter ones laid over them.
double forest_noise(Point at, std::int64_t seed) {
    static const double SIZE = defaults("VegetationPlaceholder")["patch_size_cells"].real();
    static const auto OCTAVES = table("noise", "fractal_noise")["octaves"].integer();
    double total = 0.0, weights = 0.0, weight = 1.0, size = SIZE;
    for (std::int64_t octave = 0; octave < OCTAVES; ++octave) {
        total += weight * smooth_noise({at.x / size, at.y / size}, seed + octave);
        weights += weight;
        weight /= 2;
        size /= 2;
    }
    return total / weights;
}

// As numpy.quantile finds it between two of them.
double quantile(std::vector<double> values, double share) {
    std::ranges::sort(values);
    const double at = static_cast<double>(values.size() - 1) * share, part = at - std::floor(at);
    const auto place = static_cast<std::size_t>(at);
    const double below = values[place], above = values[std::min(place + 1, values.size() - 1)];
    return part >= 0.5 ? above - (above - below) * (1 - part) : below + (above - below) * part;
}

Marks vegetation_of(const Area& area, const Marks& terrain, const Marks& desert, const std::vector<double>& means, std::int64_t seed,
                    Point origin, double forests) {
    static const double TREELINE = defaults("VegetationPlaceholder")["treeline_c"].real();
    const Grid& grid = area.grid();
    Marks found;
    for (std::size_t flat = 0; flat < terrain.size(); ++flat) {
        if (terrain[flat] != LAND || desert[flat] || means[flat] < TREELINE) {
            found.push_back(as_mark(Vegetation::BARREN));
            continue;
        }
        const Point at = grid.centre(grid.cell(static_cast<int>(flat)));
        const bool forest = forest_noise({at.x + origin.x, at.y + origin.y}, seed) >= forests;
        found.push_back(as_mark(forest ? Vegetation::FOREST : Vegetation::GRASS));
    }
    return found;
}

}  // namespace

double forests_from(const Grid& grid, const std::vector<std::uint8_t>& terrain, std::int64_t seed) {
    static const double SHARE = defaults("VegetationPlaceholder")["forest_share"].real();
    const bool any_land = std::ranges::find(terrain, LAND) != terrain.end();
    std::vector<double> noise;
    for (int flat = 0; flat < grid.count(); ++flat)
        if (!any_land || terrain[static_cast<std::size_t>(flat)] == LAND) noise.push_back(forest_noise(grid.centre(grid.cell(flat)), seed));
    return quantile(std::move(noise), 1 - SHARE);
}

Layers made(const World& world, const Bounds& bounds, const Grid& grid, std::int64_t seed, const std::optional<Beside>& beside) {
    static constexpr double HALF = 0.5;
    const Area area(bounds, grid);
    const Neighbours neighbours(grid);
    const Shapes shapes = world.shapes(bounds);
    const Marks desert = area.covered(shapes.deserts, HALF);
    Layers found;
    found.height_m = mean_heights(area, world.heights(bounds));
    found.terrain = terrain_of(area, shapes, beside ? beside->river_margin_km : 0.0);
    found.stream = streams_of(area, world.streams(bounds), found.terrain, neighbours);
    found.relief = relief_of(grid, found.height_m, found.terrain, neighbours);
    const std::vector<double> means = yearly_means(area, found.height_m);
    found.temperature = temperature_of(means, desert);
    found.vegetation = vegetation_of(area, found.terrain, desert, means, seed, beside ? beside->origin : Point{},
                                     beside ? beside->forests_from : forests_from(grid, found.terrain, seed));
    return found;
}

}  // namespace rail::places
