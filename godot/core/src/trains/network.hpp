// The way along laid track: which stations it joins, the way from one to another with the speed on
// each stretch, and how far that is (railroads.sim.track_network). Trains pass through stations,
// which join track only by their two ends, and may turn round in them; in a station with more
// platforms they may cross to the one beside. An engine shed is only ever the end of a way.
#pragma once

#include <cstdint>
#include <functional>
#include <limits>
#include <memory>
#include <optional>
#include <set>
#include <unordered_map>
#include <vector>

#include "../constructions.hpp"
#include "train.hpp"

namespace rail {

// The track an engine runs on: rails, only those under wires, or a maglev guideway.
struct Runs {
    bool electric = false;
    bool maglev = false;
    bool operator==(const Runs&) const = default;
};
inline Runs runs_on(const Engine& engine) { return {engine.electric(), engine.maglev()}; }

// It runs on the railway's own land and cells (Land::rails, Constructions::rails), which on squares are small squares:
// there every cell here is one of those, but for the stations ways run between, which are known by the cell of the
// map they are the station of, as everywhere else.
class Network {
public:
    Network(const Land& land, const Constructions& built) : land_(land.rails()), built_(built.rails()) {}
    Network(const Network&) = delete;
    Network& operator=(const Network&) = delete;

    const Grid& grid() const { return land_.grid(); }
    const Constructions& built() const { return built_; }

    const std::set<Cell>& connected();

    // The way from one station to another, or an engine shed; none without track joining them.
    WayPtr route(Cell start, Cell end, Runs runs = {});
    std::optional<double> route_length(Cell start, Cell end, Runs runs = {});
    // How many cells of fuel that way takes, by what each cell on it burns.
    std::optional<double> fuel_length(Cell start, Cell end, Runs runs = {});
    double path_fuel_length(const Way& way);

    // The way on for a train that comes into a cell of track by a point, to one station cell.
    WayPtr way_on(Cell cell, int entry, Cell arrival, Runs runs = {});
    // The same to each of several, with what each costs, where crossing a cell outside them costs
    // `extra` more; only those costing no more than `most`.
    struct Found {
        Cell arrival;
        double cost;
        WayPtr way;
    };
    using Extra = std::function<double(Cell cell, int entry, int exit)>;
    std::vector<Found> ways_avoiding(Cell cell, int entry, const std::vector<Cell>& arrivals, const Extra& extra,
                                     Runs runs, double most);

    // The track point of a cell that a point on its edge lies at.
    int entry_point(Cell cell, Point point) const;
    double speed_in(Cell cell);
    bool leads(Cell cell, int entry, int exit, Runs runs);
    // Whether a point on the map lies in a station or an engine shed.
    bool in_stop(Point point);
    Cell cell_at(Point point) const { return grid().cell_at(point.x, point.y); }
    // The cell of track trains stop in at a station, and where its middle lies; a cell that is no station is its own.
    Cell stop(Cell station) const { return built_.stop_of(station).value_or(station); }
    Point middle(Cell station) const { return grid().centre(stop(station)); }
    // What a cell of track is known by: where trains stop in it, the station, else the cell itself.
    Cell known_as(Cell cell) const { return built_.station_over(cell).value_or(cell); }

private:
    static constexpr int NOWHERE = -1;   // no entry point: a train that starts in the cell
    static constexpr int CROSSING = -1;  // the step from one platform to the one beside it

    struct Piece {
        Ends ends;
        bool electric, maglev, rails;
    };
    // What is known of each cell trains can be in.
    struct Node {
        Cell cell;
        bool stop = false;
        bool shed = false;
        Ends ends{};  // of a stop
        std::vector<Piece> pieces;
        std::vector<int> beside;  // the other platforms of its station next to it
        double speed = -1.0;
        double burn = -1.0;
    };
    struct Step {
        int before;
        int node;
        int exit;
    };
    struct Reached {
        int order = -1;
        int entry = NOWHERE;
        int last = -1;
    };
    struct Open {
        double cost;
        int count;
        int node;
        int entry;
        int last;
        bool operator<(const Open& other) const {
            return cost != other.cost ? cost > other.cost : count > other.count;
        }
    };
    // A search for ways from one place, taken up again for the next way asked for from there.
    struct Search {
        std::vector<Step> taken;
        std::vector<Open> open;
        std::vector<std::uint16_t> seen;  // a bit for each entry point of each node
        std::vector<Reached> first;
        int count = 0;
        int order = 0;
    };
    struct Arrived {
        std::vector<Step> trail;
        int node;
    };

    void renew();  // looks at all the track again once it changed
    int node_of(Cell cell) const;
    bool joins(int node, int entry) const;
    template <class Take>
    void each_exit(const Node& node, int entry, Runs runs, Take take) const;
    std::optional<Arrived> reach(int start, int entry, const std::vector<int>& arrivals, Runs runs);
    std::vector<int> arrivals_at(Cell end) const;
    static std::vector<Step> trail_of(const std::vector<Step>& taken, int last);
    std::vector<Point> points_of(const Arrived& found) const;
    WayPtr way_of(const Arrived& found);
    double speed_of(int node);
    double burn_of(Cell cell);
    bool leads_elsewhere(Cell station) const;

    static std::uint64_t key(int start, int end, Runs runs) {
        return (static_cast<std::uint64_t>(static_cast<std::uint32_t>(start)) << 32 |
                static_cast<std::uint32_t>(end)) << 2 | (runs.electric ? 2u : 0u) | (runs.maglev ? 1u : 0u);
    }

    const Land& land_;
    const Constructions& built_;
    int version_ = -1;
    std::vector<int> places_;  // each cell's node, or -1
    std::vector<Node> nodes_;
    std::vector<double> lengths_;  // of the step across each track point
    std::unordered_map<std::uint64_t, Search> searches_;
    std::unordered_map<std::uint64_t, WayPtr> routes_;
    std::unordered_map<std::uint64_t, std::optional<double>> route_lengths_, fuel_lengths_;
    std::optional<std::set<Cell>> connected_;
};

}  // namespace rail
