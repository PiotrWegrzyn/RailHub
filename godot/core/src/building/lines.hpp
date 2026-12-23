// Which way every track runs over the ground, for drawing track and the trains on it: the middle line
// of each track of each piece, in metres from the middle of its cell, and how high it runs on bridges
// and on the ramps up to them. One track turns out of another in one curve and wide track closes up
// where it runs into narrower.
#pragma once

#include <map>
#include <optional>
#include <tuple>
#include <vector>

#include "../constructions.hpp"

namespace rail {

// How many metres of the model a cell is across.
constexpr double CELL_METRES = 73.0;

struct Spot3 {
    double x, y, up;
};
using Path3 = std::vector<Spot3>;

struct Lanes {
    Track piece;
    // From its first end to its second: its own tracks from the right to the left of that way, one to
    // four, then those by which it joins the other tracks of the one it branches off.
    std::vector<Path3> paths;
    std::array<bool, 2> open{};  // whether nothing joins it at its ends
    bool lifted = false;         // whether any of it runs above the ground
    int leaves = -1;             // which of its ends it branches off other track at
};

// A bridge from the foot of one ramp to the foot of the other, however many cells it takes, in metres
// from the map's corner; where it is level and where its ramps begin are metres along its line.
struct Span {
    std::vector<Cell> cells;
    Track piece;
    bool flyover = false;  // whether any of it goes over other track
    double high = 0.0;
    std::vector<Point> line;
    double foot = 0.0, level = 0.0, level_to = 0.0, foot_to = 0.0;
};

class Lines {
public:
    // With `guideways`, the ways of maglevs in place of the rails.
    Lines(const Constructions& built, const Land& land, bool guideways = false)
        : built_(built), grid_(land.grid()), guideways_(guideways) {}

    std::vector<Lanes> at(Cell cell);
    // The middle of a piece, all its tracks together, in metres on the map.
    Path3 middle(const Track& piece);
    std::vector<Span> spans();
    // All the pieces of the bridge one belongs to.
    std::vector<Track> bridge_of(const Track& piece) const;
    // Whether wires go on past an end of a piece that has them, in its own cell or the next.
    bool wired_on(const Track& piece, int point) const;

private:
    using Key = std::tuple<Cell, Ends, int>;
    using Path = std::vector<Point>;
    using Sides = std::vector<double>;
    struct Branch {
        std::vector<Sides> joins;  // for each of its tracks those it joins, the one it leaves from first
    };
    enum class Meets { NOTHING, TRACK, BRIDGE, STOP };

    std::vector<Track> tracks_at(Cell cell) const;
    Track through(Cell stop) const;
    bool comes_in(Cell stop) const;
    std::vector<Track> joined(Cell cell, int point) const;
    bool is_open(const Track& piece, int point) const;
    double short_by(const Track& piece, int point) const;
    Meets meets(const Track& piece, int point) const;
    int width_beyond(const Track& piece, int point) const;
    std::array<Sides, 2> ends_of(const Track& piece);
    double aside(const Track& piece, int point) const;
    const std::optional<Branch>& branch(const Track& piece, int point);
    std::optional<Branch> find_branch(const Track& piece, int point);
    bool turns_out(const Track& piece, int point, const Track& main, double lane, double mine) const;
    Path centre_line(const Track& piece);
    std::vector<Path> lanes_of(const Track& piece, const Path& line);
    std::vector<Path> branched(const Track& piece, const Path& line);
    double rise(const Track& piece, double along, double length);
    // How high a bridge lies, which is the same all along it: over other track if any of it does.
    double height_of(const Track& piece);
    // How far past an end of its own cell the ramp of a bridge runs, and how far inside that it begins, in metres: over
    // track to the end of the next cell, and as near to what runs below as the pier standing there is clear of that.
    double ramp_out(const Track& piece, int point);
    double ramp_in(const Track& piece, int point);
    Point half_step(int point) const;

    const Constructions& built_;
    const Grid& grid_;
    bool guideways_;
    std::map<Key, std::optional<Branch>> branches_;
    std::map<std::pair<Cell, int>, double> ramps_in_;
    std::map<std::pair<Cell, Ends>, double> heights_;
};

}  // namespace rail
