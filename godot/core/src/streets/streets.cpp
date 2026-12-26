#include "streets.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <map>
#include <set>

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
    } else {
        blocks();
        dress(args.real("viewer", 45.0));
        const bool no_more = args.truth("ground");
        const auto [top, bottom] = stretch(args, "rows", grid.rows());
        const auto [left, right] = stretch(args, "cols", grid.cols());
        for (int row = top; row < bottom; ++row)
            for (int col = left; col < right; ++col) {
                ground_square({row, col}, shown);
                if (no_more) continue;
                lay_square({row, col}, shown);
                line_square({row, col}, shown);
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

const SquareTown& Streets::blocks() {
    if (squares_ == nullptr) squares_ = std::make_unique<SquareTown>(game_.built, game_.land);
    squares_->follow(age().motoring);
    return *squares_;
}

// The roads round a cell of a map of squares and the ground of its block, a number for each of its four sides as
// for the six of a hexagon. A road runs along a side with land on both sides of it and a town's cell on either,
// surfaced as the busier of the two has it; at a corner two more may leave where a hexagon's has one, and the better
// surfaced of them is told.
void Streets::ground_square(Cell cell, Shown& shown) const {
    const Grid& grid = game_.land.grid();
    static constexpr int FOUR = 4;
    static constexpr Cell BESIDE[FOUR] = {{0, 1}, {-1, 0}, {0, -1}, {1, 0}};  // as the grid's sides go
    const auto road = [&](Cell one, Cell other) { return squares_->road(one, other) + 1; };
    const auto flowing = [&](Cell one, int side) {
        return grid.contains(one) && (game_.land.stream[static_cast<std::size_t>(grid.flat(one))] >> side & 1) != 0;
    };
    const int floor = static_cast<int>(squares_->at(cell).floor());
    std::array<int, FOUR> along{}, away{}, grounds{};
    bool laid = floor != 0;
    for (int side = 0; side < FOUR; ++side) {
        const auto at = static_cast<std::size_t>(side);
        const Cell by = BESIDE[at], on = BESIDE[(at + 1) % FOUR];
        const Cell across = {cell.row + by.row, cell.col + by.col}, next = {cell.row + on.row, cell.col + on.col};
        const Cell corner = {across.row + on.row, across.col + on.col};
        along[at] = road(cell, across);
        away[at] = std::max(road(across, corner), road(next, corner));
        grounds[at] = floor;
        laid = laid || along[at] != 0 || away[at] != 0;
        if (along[at] != 0 && (flowing(cell, side) || flowing(across, (side + FOUR / 2) % FOUR))) along[at] += OVER_WATER;
    }
    if (!laid) return;
    shown.cells.insert(shown.cells.end(), {cell.row, cell.col});
    shown.edges.insert(shown.edges.end(), along.begin(), along.end());
    shown.spokes.insert(shown.spokes.end(), away.begin(), away.end());
    shown.grounds.insert(shown.grounds.end(), grounds.begin(), grounds.end());
}

// The layouts of plots are drawn up on the sixths of a hexagon: a square cell is laid out as one, and everything
// then moved to where it lies in the square and turned to stand square to its sides. Nothing stands on a place that
// is taken or on the road.
void Streets::lay_square(Cell cell, Shown& shown) const {
    const Sixths sixths = squares_->at(cell).sixths();
    if (std::ranges::none_of(sixths, is_plot)) return;
    const Point middle = game_.land.grid().centre(cell);
    const auto from_middle = [&](double x, double y) { return Point{x - middle.x, y - middle.y}; };
    const auto free = [&](Point from, Point to) {
        return squares_->is_free(cell, SquareTown::onto_square(from_middle(from.x, from.y))) &&
               squares_->is_free(cell, SquareTown::onto_square(from_middle(to.x, to.y)));
    };
    Standing laid;
    plots_->stand(cell, middle, sixths, free, laid);
    // The fence round the plots of a hexagon stands in lengths along each side, so far out; one between two plots
    // runs out from the middle along the line between two sixths.
    static const double ring = layouts().all[static_cast<std::size_t>(layouts().fences)].puts.front().out;
    constexpr int LENGTHS = 9, SIXTHS_ROUND = 6;
    // How far from a place something stands on the middle of a pond keeps, in metres: a pond is some sixteen across.
    constexpr double POND_ROOM = 9.0;
    const double sixth = std::numbers::pi / 3;
    struct Length {
        int model;
        double across, way;
    };
    std::array<std::vector<Length>, SIXTHS_ROUND> fenced;
    const auto moved = [&](Point from) {
        const Point at = SquareTown::onto_square(from);
        return Point{(middle.x + at.x) * CELL_METRES, (middle.y + at.y) * CELL_METRES};
    };
    for (std::size_t model = 0; model < laid.things.size(); ++model) {
        const Floats& all = laid.things[model];
        for (std::size_t i = 0; i + 2 < all.size(); i += 3) {
            const Point from = from_middle(all[i] / CELL_METRES, all[i + 1] / CELL_METRES);
            const double x = from.x * CELL_METRES, y = from.y * CELL_METRES, way = std::atan2(y, x);
            const double faces = std::nearbyint(way / sixth) * sixth;
            const double out = x * std::cos(faces) + y * std::sin(faces), across = y * std::cos(faces) - x * std::sin(faces);
            if (std::abs(out - ring) < 0.02) {
                // a length of the fence round the plots: laid anew below, along the square's sides
                const int side = ((static_cast<int>(std::nearbyint(way / sixth)) % SIXTHS_ROUND) + SIXTHS_ROUND) % SIXTHS_ROUND;
                fenced[static_cast<std::size_t>(side)].push_back({static_cast<int>(model), across, all[i + 2] - faces * 180 / std::numbers::pi});
                continue;
            }
            const bool between = std::abs(std::abs(way - faces) - sixth / 2) < 0.01;
            // A pond lies wide on the ground: its edge keeps off the places something stands on, not its middle alone,
            // or its water would stand at the foot of a wall.
            if (things().models[model].starts_with("pond") && !squares_->has_room(cell, SquareTown::onto_square(from), POND_ROOM / CELL_METRES))
                continue;
            const Point at = moved(from);
            shown.standing.thing(static_cast<int>(model), at.x, at.y, all[i + 2] + (between ? 0.0 : SquareTown::turn_at(from)));
        }
    }
    for (std::size_t kind = 0; kind < laid.trees.size(); ++kind) {
        const Floats& all = laid.trees[kind];
        for (std::size_t i = 0; i + 2 < all.size(); i += 3) {
            const Point at = moved(from_middle(all[i] / CELL_METRES, all[i + 1] / CELL_METRES));
            shown.standing.tree(static_cast<int>(kind), at.x, at.y, all[i + 2]);
        }
    }
    // Nine lengths close each side of the square where five close a hexagon's: each takes the look of the length of
    // its sixth nearest to it there, a gate no more than once.
    const double step = 2 * ring / LENGTHS;
    std::array<int, SIXTHS_ROUND> plain{};
    for (std::size_t side = 0; side < fenced.size(); ++side) {
        std::map<int, int> counted;
        int most = 0;
        for (const Length& one : fenced[side])
            if (++counted[one.model] > most) {
                most = counted[one.model];
                plain[side] = one.model;
            }
    }
    std::array<bool, SIXTHS_ROUND> gated{};
    for (int side = 0; side < 4; ++side) {
        const double turn = side * std::numbers::pi / 2, c = std::cos(turn), n = std::sin(turn);
        for (int length = 0; length < LENGTHS; ++length) {
            const double along = (length - LENGTHS / 2) * step;
            const Point at = {ring * c - along * n, ring * n + along * c};
            const double way = std::atan2(at.y, at.x);
            const auto of = static_cast<std::size_t>(((static_cast<int>(std::nearbyint(way / sixth)) % SIXTHS_ROUND) + SIXTHS_ROUND) % SIXTHS_ROUND);
            if (fenced[of].empty() || !squares_->is_free(cell, {at.x / CELL_METRES, at.y / CELL_METRES})) continue;
            const double across = ring * std::tan(way - std::nearbyint(way / sixth) * sixth);
            const Length& like = *std::ranges::min_element(fenced[of], {}, [&](const Length& one) { return std::abs(one.across - across); });
            int model = like.model;
            if (model != plain[of]) {
                if (gated[of]) model = plain[of];
                gated[of] = true;
            }
            shown.standing.thing(model, (middle.x * CELL_METRES) + at.x, (middle.y * CELL_METRES) + at.y, 90.0 * side + like.way);
        }
    }
    for (const Fence& fence : fences_of_square(game_.built, game_.land, cell, viewer_)) {
        shown.fences.insert(shown.fences.end(), {cell.row, cell.col, fence.side, fence.style, fence.gate});
        shown.fences_on_track.push_back(fence.on_track);
    }
}

// What goes along the roads on the western and the northern side of a cell of a map of squares, which are its own:
// a road runs where land lies on both sides and a town's cell on either, surfaced as the busier of the two has it.
// Nobody stands on the railway.
void Streets::line_square(Cell cell, Shown& shown) const {
    const Grid& small = game_.land.rails().grid();
    const Constructions& rails = game_.built.rails();
    if (game_.land.terrain_at(cell) != Terrain::LAND) return;
    const Point corner = {static_cast<double>(cell.col), static_cast<double>(cell.row)};
    struct Side {
        Cell across;
        Point to;
    };
    for (const Side& side : {Side{{cell.row, cell.col - 1}, {corner.x, corner.y + 1}},
                             Side{{cell.row - 1, cell.col}, {corner.x + 1, corner.y}}}) {
        const Surface surface = squares_->road(cell, side.across);
        if (surface == NO_ROAD) continue;
        Road road;
        road.from = {2 * cell.col, 2 * cell.row};
        road.to = {static_cast<int>(2 * side.to.x), static_cast<int>(2 * side.to.y)};
        road.surface = surface;
        road.lies = {{corner, side.to}};
        for (const Passing& one : traffic_->along(road)) {
            const Cell under = small.cell_at(one.at.x, one.at.y);
            if (!small.contains(under) || !rails.at(under).empty()) continue;
            shown.standing.thing(one.model, one.at.x * CELL_METRES, one.at.y * CELL_METRES, one.way);
        }
        // Where track on one of the road's small squares runs across it the road is closed for a train, and
        // something lies between the rails; track along it lies in the road as a tramway does.
        const bool down = side.to.x == corner.x;  // the road runs north and south
        const int fine = small.fine();
        for (int nth = 1; nth < fine; ++nth) {
            const Cell under = down ? Cell{cell.row * fine + nth, cell.col * fine} : Cell{cell.row * fine, cell.col * fine + nth};
            double spread = -1.0, way = 0.0;
            for (const Track& piece : rails.track_at(under)) {
                const Point from = small.track_points()[static_cast<std::size_t>(piece.ends[0])];
                const Point to = small.track_points()[static_cast<std::size_t>(piece.ends[1])];
                const bool across = down ? from.x * to.x < -1e-12 : from.y * to.y < -1e-12;
                const double wide = (static_cast<int>(piece.width) - 1) * 2.5 / CELL_METRES;
                if (!across || wide <= spread) continue;
                spread = wide;
                way = std::atan2(to.y - from.y, to.x - from.x) * 180 / std::numbers::pi;
            }
            if (spread < 0) continue;
            const LevelCrossing crossing = level_crossing(small.centre(under), way, spread, surface, age().age, viewer_);
            for (const Closure& one : crossing.closures)
                shown.standing.thing(one.model, one.at.x * CELL_METRES, one.at.y * CELL_METRES, one.way);
            if (!crossing.planks) continue;
            const Planks& planks = *crossing.planks;
            for (const double part : {planks.at.x * CELL_METRES, planks.at.y * CELL_METRES, planks.way, planks.spread * CELL_METRES,
                                      planks.reach * CELL_METRES, planks.made + 1.0})
                shown.planks.push_back(static_cast<float>(part));
        }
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
            // What a cell's places hold follows from who lives up to two cells away.
            const auto changed = game_.built.changed_since(args.integer("version"));
            if (!changed) return {};
            std::set<Cell> found;
            for (const Cell cell : *changed)
                for (const Near& near : game_.land.grid().within(cell, 2)) found.insert(near.cell);
            return listed(found, [](Cell cell) { return cell; });
        }
        std::optional<Age> seen;
        if (const Value* age = args.find("age"); age != nullptr && age->find("age") != nullptr)
            seen = Age{static_cast<int>((*age)["age"].integer()), (*age)["motoring"].truth()};
        const auto changed = now().changed_since(args.integer("version"), seen);
        if (!changed) return {};
        return listed(*changed, [&](int cell) { return map_->hexes().cell(cell); });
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
