// Planning track between two cells the way a player lays it (railroads.sim.routes): the cheapest way
// that turns no more than track may in any cell, bridging rivers and lakes, tunnelling through
// mountains and going round buildings where it can. Track already laid is joined and run along, a
// station is joined only at its ends, and one no track joins yet turns to the way track comes in.
#pragma once

#include <cstdint>
#include <deque>
#include <map>
#include <optional>
#include <set>
#include <vector>

#include "../constructions.hpp"
#include "../steps.hpp"
#include "clearing.hpp"
#include "room.hpp"

namespace rail {

// What new track is to be.
struct TrackWish {
    TrackWidth width = TrackWidth::SINGLE;
    bool electric = false;
    bool maglev = false;
    // The kind of bridge the player picked, or nothing for the cheapest open one that carries the
    // track. Only a kind picked that goes over track makes flyovers; else track crosses on the level.
    std::optional<Bridge> bridge;
    std::vector<Bridge> open;  // the kinds that can be built

    std::optional<Bridge> over_water() const;
    std::optional<Bridge> flyover() const;
    bool operator==(const TrackWish&) const = default;
};

bool stands(const Constructions& built, const Track& track);  // whether just this piece is laid

// Planned track. `turns` are the stations no track joins yet with the ends they turn to.
struct Route {
    // A piece as it will be once laid, with the track it takes the place of: a dead end turned to
    // where the way goes, or track made wider or given wires.
    struct Piece {
        Track track;
        std::optional<Track> old;
    };
    std::vector<Cell> cells;
    std::vector<Piece> pieces;
    double cost = 0.0;
    std::map<Cell, Ends> turns;

    std::vector<Piece> changes(const Constructions& built) const;  // those laying it builds
};

// Keeps its room to search in between plans, so that one can be made for every move of the pointer. It plans on the
// railway's own land and cells (Land::rails, Constructions::rails), which on squares are small squares.
class Planner {
public:
    Planner(const Land& land, const Constructions& built);

    // One way at a time: beginning another leaves the one before it unfinished for good.
    Steps<std::optional<Route>> plan(Cell start, Cell end, TrackWish wish);

private:
    // Cells are numbered row by row with a border round the map, so that a step from any cell on it
    // lands on a numbered one; a state is a cell's number times 16 plus the point track came in by.
    static constexpr int BORDER = 2, ANYWHERE = 15, STATES = 16;
    static constexpr std::uint32_t NOWHERE = ~0u;
    using Bits = std::uint32_t;

    struct Bed {
        std::optional<TrackBed> bed;
        Bits takes = 0;  // a bit for each bed
        std::optional<double> factor;
    };
    struct Leaving {  // what leaving a cell takes
        double cost = 0.0, along_cost = 0.0;
        std::array<std::uint16_t, STATES> laid{};  // where track there runs on to, by where it came in
        Bits fits = 0;                             // the points it may leave by, as far as corners go
    };
    struct State {
        double best = 0.0;
        std::uint32_t came = NOWHERE, seen = 0, done = 0;  // the last two by the number of the search
    };
    struct Seed {
        int point;
        bool only_along;  // from there it can only run along track already laid
    };
    // What one plan knows of a cell it came to, made as the search first reaches the cell: on a map of small squares
    // a plan comes to few of them.
    struct Site {
        Bed ground;
        Leaving leaving;
        double to_end = 0.0;
        Bits enters = ~Bits{0};  // the points track may come into it by
        bool ground_known = false, leaving_known = false, to_end_known = false;
        std::array<State, STATES> states{};
    };
    Site& site(std::uint32_t number) const;
    State& state(std::uint32_t key) const { return site(key / STATES).states[key % STATES]; }

    Steps<std::optional<Route>> plan_one(Cell start, Cell end);
    Steps<std::optional<Route>> search(std::vector<Seed> seeds, std::vector<int> joins);
    Route route(std::uint32_t key, std::optional<int> join) const;
    Track over_track(const Track& piece) const;
    Ends loose_end(Cell cell, int joined, TrackBed bed) const;
    Track piece(Cell cell, Ends ends, TrackBed bed) const;

    std::uint32_t number(Cell cell) const {
        return static_cast<std::uint32_t>((cell.row + BORDER) * columns_ + cell.col + BORDER);
    }
    Cell cell(std::uint32_t number) const {
        const int at = static_cast<int>(number);
        return {at / columns_ - BORDER, at % columns_ - BORDER};
    }
    double open(std::uint32_t number);
    const Leaving& leave(std::uint32_t number);
    Bits fits(std::uint32_t number) const;
    const Bed& ground(std::uint32_t number) const;
    std::optional<double> cell_cost(Cell cell) const;
    bool takes(Cell cell) const { return built_.is_stop(cell) || cell_cost(cell); }
    std::vector<int> joins(Cell cell) const;
    void share_stations(std::vector<int>& from, std::vector<int>& into) const;
    std::optional<int> join(int entry, const std::vector<int>& joins) const;
    bool came_along(std::uint32_t key) const;
    std::optional<int> run_on(int entry) const;
    bool started(std::uint32_t key) const { return state(key).came == NOWHERE; }

    const Land& land_;
    const Constructions& built_;

    // How track runs from cell to cell on this grid, by track point.
    int points_, columns_;
    Bits edges_ = 0;
    std::vector<int> corners_;
    std::array<Bits, STATES> exits_{};
    std::vector<std::vector<double>> turns_;
    std::array<std::array<double, STATES>, STATES> bends_{};
    std::vector<double> lengths_;
    std::vector<int> entries_;
    std::array<std::vector<int>, 2> steps_;
    std::array<std::vector<std::array<int, 2>>, 2> flanks_;

    // Each cell's site in this plan, and the plan it was made in.
    mutable std::vector<std::uint32_t> spot_, spot_of_;
    mutable std::deque<Site> sites_;

    // One plan's own.
    Cell start_, end_;
    TrackWish wish_;
    std::optional<Bridge> water_bridge_;
    Point from_, to_;
    double reach_ = 0.0;
    Bits ways_out_ = 0, ways_in_ = 0;
    std::uint32_t plan_ = 0, search_ = 0;
};

// `built` and `land` are the railway's own here too.
double route_price(const Constructions& built, const Land& land, const Route& route, int anger, const Shares& shares);
// The buildings laying it moves aside, in the order it moves them.
Buildings in_the_way(const Constructions& built, const Route& route);
// Lays it, making room as it goes; the cells of the railway that changed.
std::set<Cell> lay_route(Constructions& built, Room& room, const Route& route);

}  // namespace rail
