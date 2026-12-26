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
    }
    int dense, park, square, market, seed, setts, streets;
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
        block.road = busy >= rules().streets ? (motoring ? ASPHALT : STREET) : busy >= rules().setts ? SETTS : DIRT;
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
}

bool SquareTown::is_free(Cell cell, Point from_middle) const {
    // The block lies between the halves of the road round the cell, six of its seven small squares across.
    const double across = (from_middle.x + 0.5) * 7 - 0.5, down = (from_middle.y + 0.5) * 7 - 0.5;
    if (across < 0 || down < 0 || across >= 6 || down >= 6) return false;
    const int place = static_cast<int>(down / 2) * SIDE + static_cast<int>(across / 2);
    return (at(cell).taken >> place & 1) == 0;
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
