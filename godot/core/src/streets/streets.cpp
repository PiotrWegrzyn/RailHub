#include "streets.hpp"

#include <algorithm>

#include "../building/building.hpp"
#include "../building/lines.hpp"
#include "../money/boards.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"
#include "fences.hpp"
#include "things.hpp"

namespace rail {

using namespace streets;

namespace {

// In the number of a road: a minor river runs under it, or over a dirt track, which has no bridge and fords it.
constexpr int OVER_WATER = 8;

// From the first of "rows" or "cols" to before the last, as far as the map goes; all of them where none are given.
std::pair<int, int> stretch(const Args& args, std::string_view name, int most) {
    const Value* given = args.find(name);
    if (given == nullptr) return {0, most};
    const auto end = [&](int place) { return std::clamp(static_cast<int>((*given)[place].integer()), 0, most); };
    return {end(0), end(1)};
}

Dict by_name(std::vector<Floats>& all, const std::vector<std::string>& names) {
    Dict found;
    for (std::size_t i = 0; i < all.size(); ++i)
        if (!all[i].empty()) found.set(names[i], std::move(all[i]));
    return found;
}

}  // namespace

// What everything on some cells of the map is, as "streets" gives it.
struct Streets::Shown {
    Ints cells, edges, spokes, grounds, fences, fences_on_track;
    Floats planks;
    Standing standing;
};

Age Streets::age() const {
    static const std::vector<int> from = [] {
        std::vector<int> found;
        for (const Value& level : table("streets", "road_surfaces")["AGES_FROM"].list())
            found.push_back(static_cast<int>(level.integer()));
        return found;
    }();
    const Boards& boards = game_.module<Boards>();
    int lowest = 0;
    for (const GoodsTile tile : all_of<GoodsTile>())
        if (const int level = boards.now().supply[tile]; level > 0 && (lowest == 0 || level < lowest)) lowest = level;
    const auto reached = std::count_if(from.begin() + 1, from.end(), [&](int level) { return level <= lowest; });
    const Kinds& kinds = game_.module<Trade>().kinds();
    return {static_cast<int>(reached), kinds.need_open(BuildingKind::TENEMENT, Need::CARS, boards.year())};
}

const TownMap& Streets::now() {
    if (map_ == nullptr) map_ = std::make_unique<TownMap>(game_.built, game_.land, game_.module<Works>().stations());
    map_->follow(age());
    return *map_;
}

void Streets::dress(double viewer) {
    const int here = age().age;
    if (here != dressed_age_) traffic_.emplace(here);
    if (here != dressed_age_ || viewer != viewer_) plots_.emplace(here, viewer);
    dressed_age_ = here;
    viewer_ = viewer;
}

Value Streets::shown(const Args& args) {
    Shown shown;
    const Grid& grid = game_.land.grid();
    if (on_hexagons()) {
        now();
        dress(args.real("viewer", 45.0));
        const bool no_more = args.truth("ground");
        const auto [top, bottom] = stretch(args, "rows", grid.rows());
        const auto [left, right] = stretch(args, "cols", grid.cols());
        for (int row = top; row < bottom; ++row)
            for (int col = left; col < right; ++col) {
                const int cell = grid.flat({row, col});
                lay_ground(cell, shown);
                if (no_more) continue;
                lay_plots(cell, shown);
                raise_fences(cell, shown);
                line_roads(cell, shown);
            }
    }
    return Dict{{"cells", shown.cells},
                {"edges", shown.edges},
                {"spokes", shown.spokes},
                {"grounds", shown.grounds},
                {"things", by_name(shown.standing.things, things().models)},
                {"trees", by_name(shown.standing.trees, things().tree_names)},
                {"fences", shown.fences},
                {"fences_on_track", shown.fences_on_track},
                {"planks", shown.planks}};
}

// The roads round a cell and the ground of its sixths.
void Streets::lay_ground(int cell, Shown& shown) const {
    const Hexes& hexes = map_->hexes();
    const Sixths& sixths = map_->sixths(cell);
    const auto [row, col] = hexes.cell(cell);
    std::array<int, SIDES> along{}, away{}, grounds{};
    bool laid = false;
    for (int side = 0; side < SIDES; ++side) {
        const auto at = static_cast<std::size_t>(side);
        along[at] = map_->surface(hexes.edge(cell, side)) + 1;
        away[at] = map_->surface(hexes.away(cell, side)) + 1;
        grounds[at] = static_cast<int>(floor_of(sixths[at]));
        laid = laid || along[at] != 0 || away[at] != 0 || grounds[at] != 0;
        if (along[at] == 0) continue;
        const int here = game_.land.stream[static_cast<std::size_t>(cell)] >> side & 1;
        const int there = game_.land.stream[static_cast<std::size_t>(hexes.beside(cell, side))] >> (side + SIDES / 2) % SIDES & 1;
        if (here != 0 || there != 0) along[at] += OVER_WATER;
    }
    if (laid) {
        shown.cells.insert(shown.cells.end(), {row, col});
        shown.edges.insert(shown.edges.end(), along.begin(), along.end());
        shown.spokes.insert(shown.spokes.end(), away.begin(), away.end());
        shown.grounds.insert(shown.grounds.end(), grounds.begin(), grounds.end());
    }
}

void Streets::lay_plots(int cell, Shown& shown) const {
    const Sixths& sixths = map_->sixths(cell);
    if (std::ranges::none_of(sixths, is_plot)) return;
    const Cell here = map_->hexes().cell(cell);
    const auto free = [&](Point from, Point to) { return !map_->rails().crosses_bed(cell, from, to); };
    plots_->stand(here, game_.land.grid().centre(here), sixths, free, shown.standing);
}

void Streets::raise_fences(int cell, Shown& shown) const {
    if (map_->standing(cell).contents == 0) return;
    const Cell here = map_->hexes().cell(cell);
    for (const Fence& fence : fences_of(game_.built, game_.land, map_->rails(), here, viewer_)) {
        shown.fences.insert(shown.fences.end(), {here.row, here.col, fence.side, fence.style, fence.gate});
        shown.fences_on_track.push_back(fence.on_track);
    }
}

// What goes along the roads that belong to a cell, those it is the first of the two cells beside, what closes them for a
// train and what lies between the rails there.
void Streets::line_roads(int cell, Shown& shown) const {
    static const double hut_room = table("streets", "scenery")["HUT_ROOM"].real();
    const auto stand = [&](int model, Point at, double way) {
        shown.standing.thing(model, at.x * CELL_METRES, at.y * CELL_METRES, way);
    };
    for (int side = 0; side < SIDES / 2; ++side) {
        const int edge = map_->hexes().edge(cell, side);
        if (map_->surface(edge) == NO_ROAD) continue;
        for (const Passing& one : traffic_->along(map_->road(edge)))
            if (is_free(one.at, one.reach)) stand(one.model, one.at, one.way);
        for (const Closure& one : map_->crossings().closures(edge, viewer_))
            if (!one.hut || is_free(one.at, hut_room)) stand(one.model, one.at, one.way);
    }
    for (const Planks& one : map_->crossings().planks(cell))
        for (const double part : {one.at.x * CELL_METRES, one.at.y * CELL_METRES, one.way, one.spread * CELL_METRES,
                                  one.reach * CELL_METRES, one.made + 1.0})
            shown.planks.push_back(static_cast<float>(part));
}

// Whether something may stand at a spot by a road, in cells: on land, and neither where a station's house does nor
// less than so far from the bed of track.
bool Streets::is_free(Point at, double room) const {
    const Grid& grid = game_.land.grid();
    const Cell under = grid.cell_at(at.x, at.y);
    const Cell cell = {std::clamp(under.row, 0, grid.rows() - 1), std::clamp(under.col, 0, grid.cols() - 1)};
    if (game_.land.terrain_at(cell) != Terrain::LAND || map_->rails().on_bed(grid.flat(cell), at, room)) return false;
    const auto house = house_at(game_.built, grid, game_.module<Works>().stations(), cell, viewer_);
    return !house || !house->holds(at);
}

void Streets::enter(Api& api) {
    api.question("streets", [this](const Args& args) -> Value { return shown(args); });
    api.question("streets_since", [this](const Args& args) -> Value {
        // On squares nothing of a town is worked out here yet, but what stands in a cell has things of its own beside
        // it, an orchard its ladders and hives, which go with it: every cell where what is built changed.
        if (!on_hexagons()) {
            const auto changed = game_.built.changed_since(args.integer("version"));
            if (!changed) return {};
            return listed(*changed, [](Cell cell) { return cell; });
        }
        std::optional<Age> seen;
        if (const Value* age = args.find("age"); age != nullptr && age->find("age") != nullptr)
            seen = Age{static_cast<int>((*age)["age"].integer()), (*age)["motoring"].truth()};
        const auto changed = now().changed_since(args.integer("version"), seen);
        if (!changed) return {};
        return listed(*changed, [&](int cell) { return map_->hexes().cell(cell); });
    });
    // On a map of squares, where the roads of a town run along the sides of its cells, half in each: for every cell, row
    // by row, one more than what the road round it is surfaced with (Surface), and nought for a cell with no road round
    // it. As on hexagons the crowd round a cell is who lives in it and in the cells sharing a side with it: five cells
    // of nine places against seven of six sixths, nearly as much room.
    api.question("blocks", [this](const Args&) -> Value {
        static const int SETTS_FROM = static_cast<int>(table("streets", "road_surfaces")["SETTS_FROM"].integer());
        static const int STREETS_FROM = static_cast<int>(table("streets", "road_surfaces")["STREETS_FROM"].integer());
        const Grid& grid = game_.land.grid();
        Ints roads(static_cast<std::size_t>(grid.count()), 0);
        if (on_hexagons()) return Dict{{"roads", std::move(roads)}};
        std::vector<int> people(roads.size(), 0);
        std::vector<Cell> roaded;
        for (const Cell cell : game_.built.cells()) {
            const Standings here = standings_of(game_.built, game_.land, cell);
            people[static_cast<std::size_t>(grid.flat(cell))] = here.people;
            if (here.roaded() && game_.land.terrain_at(cell) == Terrain::LAND) roaded.push_back(cell);
        }
        const bool motoring = age().motoring;
        for (const Cell cell : roaded) {
            int crowd = people[static_cast<std::size_t>(grid.flat(cell))];
            for (const Cell near : grid.neighbours(cell)) crowd += people[static_cast<std::size_t>(grid.flat(near))];
            const Surface surface = crowd >= STREETS_FROM ? (motoring ? ASPHALT : STREET) : crowd >= SETTS_FROM ? SETTS : DIRT;
            roads[static_cast<std::size_t>(grid.flat(cell))] = 1 + surface;
        }
        return Dict{{"roads", std::move(roads)}};
    });
    api.question("streets_age", [this](const Args&) -> Value {
        const Age here = age();
        return Dict{{"age", here.age}, {"motoring", here.motoring}};
    });
    // What the sixths of every town cell hold and which layouts lie there, to be compared with the Python game's.
    api.question("note_streets", [this](const Args&) -> Value {
        List found;
        if (!on_hexagons()) return found;
        const TownMap& map = now();
        dress(viewer_);
        for (int number = 0; number < map.hexes().cells(); ++number) {
            const Sixths& sixths = map.sixths(number);
            if (std::ranges::all_of(sixths, [](Filler one) { return one == Filler::NONE; })) continue;
            const Cell cell = map.hexes().cell(number);
            Ints laid;
            for (const LaidOut& one : plots_->laid(cell, sixths))
                laid.insert(laid.end(), {one.layout, one.side, one.mirrored, one.part});
            found.push_back(Dict{{"cell", cell},
                                 {"sixths", listed(sixths, [](Filler one) { return name_of(one); })},
                                 {"laid", laid}});
        }
        return found;
    });
}

}  // namespace rail
