#include "squares.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>

#include "../building/spots.hpp"
#include "../tables.hpp"
#include "noise.hpp"
#include "town.hpp"

namespace rail::streets {

namespace {

struct Rules {
    Rules() {
        const Value& fillers = table("streets", "town_fillers");
        const auto number = [&](const char* name) { return static_cast<int>(fillers[name].integer()); };
        dense = number("DENSE_NEIGHBOURHOOD");
        park = number("PARK_FROM");
        square = number("SQUARE_FROM");
        market = number("MARKET_FROM");
        vegetables = fillers["VEGETABLE_SHARE"].real();
        seed = number("VEGETABLE_SEED");
        const Value& surfaces = table("streets", "road_surfaces");
        setts = static_cast<int>(surfaces["SETTS_FROM"].integer());
        streets = static_cast<int>(surfaces["STREETS_FROM"].integer());
        join = static_cast<int>(table("streets", "town_roads")["JOIN_STEPS"].integer());
    }
    int dense, park, square, market, seed, setts, streets, join;
    double vegetables;
};

const Rules& rules() {
    static const Rules found;
    return found;
}

constexpr int PLACES = 9, SIDE = 3;
// The places each sixth of a hexagon lies over in a square, the sixths facing 60 degrees on from east through south
// each: east, south-east, south-west, west, north-west and north-east.
constexpr int OVER[6][2] = {{5, 5}, {8, 7}, {6, 7}, {3, 3}, {0, 1}, {2, 1}};
// And the side of a square, as Land::stream counts them (east, north, west, south), each sixth looks at.
constexpr int LOOKS_AT[6] = {0, 3, 3, 2, 1, 1};

const double DEGREES = 180 / std::numbers::pi;

}  // namespace

Floor Block::floor() const {
    if (level == Filler::SQUARE || level == Filler::MARKET) return Floor::PAVING;
    return level == Filler::PARK ? Floor::LAWN : Floor::LAND;
}

Sixths Block::sixths() const {
    Sixths found{};
    if (level == Filler::NONE) return found;
    const bool garden = level == Filler::GARDEN || level == Filler::VEGETABLES;
    for (std::size_t sixth = 0; sixth < found.size(); ++sixth) {
        if ((taken >> OVER[sixth][0] & 1) != 0 && (taken >> OVER[sixth][1] & 1) != 0) continue;
        found[sixth] = garden && (stream >> LOOKS_AT[sixth] & 1) != 0 ? Filler::RIVERSIDE : level;
    }
    return found;
}

void SquareTown::follow(bool motoring) {
    if (version_ == built_.version() && motoring_ == motoring) return;
    version_ = built_.version();
    motoring_ = motoring;
    const Grid& grid = land_.grid();
    const auto count = static_cast<std::size_t>(grid.count());
    blocks_.assign(count, {});
    std::vector<int> people(count, 0), used(count, 0);
    std::vector<char> built(count, 0), annexed(count, 0);
    std::vector<Cell> town;
    for (const Cell cell : built_.cells()) {
        const Standings here = standings_of(built_, land_, cell);
        const auto at = static_cast<std::size_t>(grid.flat(cell));
        people[at] = here.people;
        built[at] = here.built;
        annexed[at] = here.annex;
        if (!here.roaded() || land_.terrain_at(cell) != Terrain::LAND) continue;
        town.push_back(cell);
        Block& block = blocks_[at];
        block.roaded = true;
        block.taken = built_.under_rails(cell);
        const std::vector<Construction>& standing = built_.at(cell);
        const std::vector<Taken> taken = laid_out(built_, land_, cell);
        for (std::size_t i = 0; i < standing.size(); ++i) {
            if (std::holds_alternative<Station>(standing[i])) continue;
            for (const int place : taken[i].sixths) block.taken |= 1u << place;
        }
        used[at] = std::popcount(block.taken);
        block.stream = land_.stream[at];
    }
    // As on hexagons a cell is counted with those sharing a side with it: five cells of nine places against seven
    // of six sixths.
    const auto around = [&](const std::vector<int>& of, Cell cell) {
        int sum = of[static_cast<std::size_t>(grid.flat(cell))];
        for (const Cell near : grid.neighbours(cell)) sum += of[static_cast<std::size_t>(grid.flat(near))];
        return sum;
    };
    const auto crowd = [&](Cell cell) { return around(people, cell); };
    const auto dense = [&](Cell cell) {
        int sum = built[static_cast<std::size_t>(grid.flat(cell))];
        for (const Cell near : grid.neighbours(cell)) sum += built[static_cast<std::size_t>(grid.flat(near))];
        return sum >= rules().dense;
    };
    const auto market_fits = [&](Cell cell) {
        const auto at = static_cast<std::size_t>(grid.flat(cell));
        return built[at] != 0 && dense(cell) && crowd(cell) >= rules().market && used[at] < PLACES;
    };
    for (const Cell cell : town) {
        const auto at = static_cast<std::size_t>(grid.flat(cell));
        Block& block = blocks_[at];
        const int busy = crowd(cell);
        const bool by_station = annexed[at] != 0 && dense(cell);
        if (built[at] == 0 && !by_station) continue;
        Filler level = Filler::GARDEN;
        if (dense(cell) && busy >= rules().park) level = busy >= rules().square ? Filler::SQUARE : Filler::PARK;
        // A market goes to a cell with room for it busier than every one beside it with room for one.
        bool market = !by_station && market_fits(cell);
        for (const Cell near : grid.neighbours(cell)) {
            if (!market || !market_fits(near)) continue;
            const int there = crowd(near);
            market = !(there > busy || (there == busy && grid.flat(near) < grid.flat(cell)));
        }
        if (market) level = Filler::MARKET;
        if (level == Filler::GARDEN && table_hash(cell.row, cell.col, rules().seed) < rules().vegetables) level = Filler::VEGETABLES;
        block.level = level;
    }

    // The roads: round every town cell, and from each loose piece to the nearest other. A corner where four cells
    // meet is numbered by the cell south-east of it, with one more row and column past the map's edge.
    const int across = grid.cols() + 1;
    const auto corner = [&](int row, int col) { return row * across + col; };
    const auto is_land = [&](Cell cell) { return grid.contains(cell) && land_.terrain_at(cell) == Terrain::LAND; };
    std::vector<char> runs(count * 2, 0);
    std::vector<int> nearer(static_cast<std::size_t>((grid.rows() + 1) * across), -1), corners;
    const auto piece_of = [&](int one) {
        if (nearer[static_cast<std::size_t>(one)] < 0) nearer[static_cast<std::size_t>(one)] = one;
        while (nearer[static_cast<std::size_t>(one)] != one)
            one = nearer[static_cast<std::size_t>(one)] = nearer[static_cast<std::size_t>(nearer[static_cast<std::size_t>(one)])];
        return one;
    };
    const auto lay = [&](Cell cell, int side) {
        const int at = edge(cell, side);
        if (at < 0 || runs[static_cast<std::size_t>(at)] != 0) return;
        if (!is_land(cell) || !is_land(side == 0 ? Cell{cell.row, cell.col - 1} : Cell{cell.row - 1, cell.col})) return;
        runs[static_cast<std::size_t>(at)] = 1;
        const int a = corner(cell.row, cell.col), b = side == 0 ? corner(cell.row + 1, cell.col) : corner(cell.row, cell.col + 1);
        for (const int one : {a, b})
            if (nearer[static_cast<std::size_t>(one)] < 0) corners.push_back(one);
        nearer[static_cast<std::size_t>(piece_of(a))] = piece_of(b);
    };
    for (const Cell cell : town) {
        lay(cell, 0);
        lay(cell, 1);
        lay({cell.row, cell.col + 1}, 0);
        lay({cell.row + 1, cell.col}, 1);
    }
    // The pieces from the smallest on, both from the west and there from the north on.
    std::ranges::sort(corners, {}, [&](int one) { return std::pair(one % across, one / across); });
    std::vector<int> number(nearer.size(), -1);
    std::vector<std::vector<int>> pieces;
    for (const int one : corners) {
        int& piece = number[static_cast<std::size_t>(piece_of(one))];
        if (piece < 0) {
            piece = static_cast<int>(pieces.size());
            pieces.emplace_back();
        }
        pieces[static_cast<std::size_t>(piece)].push_back(one);
    }
    std::ranges::stable_sort(pieces, {}, [](const std::vector<int>& piece) { return piece.size(); });
    if (pieces.size() > 1)
        for (const std::vector<int>& piece : pieces) {
            // From a piece of road to the nearest corner of another, at most so many sides away along those with
            // land on both sides. It starts from all the road the piece is joined to by now: starting from its own
            // corners alone, as on hexagons, its way to a third piece would run beside the road that joined it to a
            // second, along the other side of the cell between them, and a meadow would have a road all round it.
            std::vector<int> came(nearer.size(), -2), by(nearer.size(), -1);
            std::vector<std::pair<int, int>> next;
            const int whole = piece_of(piece.front());
            for (const int one : corners) {
                if (piece_of(one) != whole) continue;
                came[static_cast<std::size_t>(one)] = -1;
                next.emplace_back(one, 0);
            }
            int reached = -1;
            for (std::size_t at = 0; at < next.size() && reached < 0; ++at) {
                const auto [here, steps] = next[at];
                if (steps >= rules().join) break;
                const int row = here / across, col = here % across;
                // north, south, west and east from the corner: the side run along and the corner at its other end
                const std::pair<int, int> ways[4] = {{edge({row - 1, col}, 0), corner(row - 1, col)},
                                                     {edge({row, col}, 0), corner(row + 1, col)},
                                                     {edge({row, col - 1}, 1), corner(row, col - 1)},
                                                     {edge({row, col}, 1), corner(row, col + 1)}};
                for (int way = 0; way < 4 && reached < 0; ++way) {
                    const auto [along, there] = ways[way];
                    if (along < 0) continue;
                    const Cell cell = grid.cell(along / 2);
                    if (!is_land(cell) || !is_land(along % 2 == 0 ? Cell{cell.row, cell.col - 1} : Cell{cell.row - 1, cell.col})) continue;
                    if (came[static_cast<std::size_t>(there)] != -2) continue;
                    came[static_cast<std::size_t>(there)] = here;
                    by[static_cast<std::size_t>(there)] = along;
                    if (nearer[static_cast<std::size_t>(there)] >= 0 && piece_of(there) != piece_of(piece.front())) reached = there;
                    next.emplace_back(there, steps + 1);
                }
            }
            while (reached >= 0 && came[static_cast<std::size_t>(reached)] >= 0) {
                const int from = came[static_cast<std::size_t>(reached)];
                runs[static_cast<std::size_t>(by[static_cast<std::size_t>(reached)])] = 1;
                if (nearer[static_cast<std::size_t>(from)] < 0) corners.push_back(from);
                nearer[static_cast<std::size_t>(piece_of(reached))] = piece_of(from);
                reached = from;
            }
        }
    roads_.assign(count * 2, NO_ROAD);
    for (std::size_t at = 0; at < runs.size(); ++at) {
        if (runs[at] == 0) continue;
        const Cell cell = grid.cell(static_cast<int>(at / 2));
        const Cell other = at % 2 == 0 ? Cell{cell.row, cell.col - 1} : Cell{cell.row - 1, cell.col};
        const int busy = std::max(crowd(cell), crowd(other));
        roads_[at] = busy >= rules().streets ? (motoring ? ASPHALT : STREET) : busy >= rules().setts ? SETTS : DIRT;
    }
}

int SquareTown::edge(Cell cell, int side) const {
    const Grid& grid = land_.grid();
    const Cell other = side == 0 ? Cell{cell.row, cell.col - 1} : Cell{cell.row - 1, cell.col};
    return grid.contains(cell) && grid.contains(other) ? grid.flat(cell) * 2 + side : -1;
}

Surface SquareTown::road(Cell one, Cell other) const {
    // the side belongs to the cell further east or south
    const Cell cell = one.row > other.row || one.col > other.col ? one : other;
    const Cell beside = cell == one ? other : one;
    const int side = cell.row == beside.row ? 0 : 1;
    if (std::abs(cell.row - beside.row) + std::abs(cell.col - beside.col) != 1) return NO_ROAD;
    const int at = edge(cell, side);
    return at < 0 ? NO_ROAD : roads_[static_cast<std::size_t>(at)];
}

bool SquareTown::is_free(Cell cell, Point from_middle) const {
    // The block lies between the halves of the road round the cell, six of its seven small squares across.
    const double across = (from_middle.x + 0.5) * 7 - 0.5, down = (from_middle.y + 0.5) * 7 - 0.5;
    if (across < 0 || down < 0 || across >= 6 || down >= 6) return false;
    const int place = static_cast<int>(down / 2) * SIDE + static_cast<int>(across / 2);
    return (at(cell).taken >> place & 1) == 0;
}

bool SquareTown::has_room(Cell cell, Point from, double room) const {
    if (!is_free(cell, from)) return false;
    const unsigned taken = at(cell).taken;
    for (int place = 0; place < PLACES; ++place) {
        if ((taken >> place & 1) == 0) continue;
        // how far the spot lies from the place, a square two small squares across
        const double left = (1 + 2 * (place % SIDE)) / 14.0 - 0.5, top = (1 + 2 * (place / SIDE)) / 14.0 - 0.5, wide = 2 / 7.0;
        const double across = std::max({left - from.x, from.x - left - wide, 0.0});
        const double down = std::max({top - from.y, from.y - top - wide, 0.0});
        if (std::hypot(across, down) < room) return false;
    }
    return true;
}

Point SquareTown::onto_square(Point from) {
    if (std::hypot(from.x, from.y) < 1e-9) return from;
    const double way = std::atan2(from.y, from.x);
    const double sixth = std::numbers::pi / 3;
    const double to_hexagon = 1 / std::cos(std::remainder(way, sixth));
    const double to_square = 1 / std::max(std::abs(std::cos(way)), std::abs(std::sin(way)));
    return {from.x * to_square / to_hexagon, from.y * to_square / to_hexagon};
}

double SquareTown::turn_at(Point from) {
    if (std::hypot(from.x, from.y) < 1e-9) return 0.0;
    const double way = std::atan2(from.y, from.x) * DEGREES;
    return 90 * std::nearbyint(way / 90) - 60 * std::nearbyint(way / 60);
}

}  // namespace rail::streets
