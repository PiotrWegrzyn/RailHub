// The blocks track outside stations is cut into, and the signals at their ends, worked out once for
// each state of the track (railroads.sim.signals.Blocks): of its rails, or of its maglev guideways,
// which stand above them and are signalled apart.
#pragma once

#include <optional>
#include <utility>
#include <vector>

#include "../constructions.hpp"
#include "train.hpp"

namespace rail {

// The two tracks of quadruple track each way: the inner one, which expresses and regional units take
// first, and the outer one, which all others do.
constexpr int FAST_LANE = 0;
constexpr int SLOW_LANE = 1;
// How far trains keep from signals and from each other, in cells, and how long they wait, in months.
struct Gaps {
    double signal;     // how far short of a red signal a train stands
    double follow;     // how far behind a train it follows
    double sight;      // how far ahead of the end of its way it asks for more, not to slow for a clear signal
    double same;       // places along a path closer than this are one
    double ring_wait;  // how long trains waiting on each other all stand before one gives way
};
const Gaps& gaps();

struct Block {
    enum class Kind { NONE, SINGLE, DOUBLE, QUADRUPLE, LANES, JUNCTION };
    Kind kind = Kind::NONE;
    int number = -1;
    bool operator==(const Block&) const = default;
};

// A way across a cell, from the point it is entered by to the one it is left by.
struct Across {
    Mark entry;
    Mark exit;
    bool operator==(const Across&) const = default;
    bool reverse_of(const Across& other) const { return entry == other.exit && exit == other.entry; }
};
inline Across across(const Pass& pass) { return {pass.entry, pass.exit}; }

// The two points a way joins, whichever way it is run.
struct Link {
    Mark one;
    Mark other;
    Link() = default;
    Link(Mark a, Mark b) : one(a < b ? a : b), other(a < b ? b : a) {}
    explicit Link(const Across& way) : Link(way.entry, way.exit) {}
    bool operator==(const Link&) const = default;
    bool has(Mark mark) const { return one == mark || other == mark; }
    Mark beside(Mark mark) const { return one == mark ? other : one; }
};

// The point on a cell's edge where track runs into a block, and which way a train passing it runs.
struct SignalSpot {
    Mark at;
    Point heading;
    Cell cell;
};

class Blocks {
public:
    Blocks(const Grid& grid, const Constructions& built, bool guided);

    int version() const { return version_; }
    bool guided() const { return guided_; }
    const std::vector<SignalSpot>& spots() const { return spots_; }

    // Of a way across a cell: a flyover's own block, else the cell's.
    Block block_at(int cell, const Across& way) const;
    // Whether a train may stand there: plain double track, a flyover carrying it too.
    bool stands_on(int cell, const Across& way) const;
    // Whether two trains crossing a cell on these ways and tracks of quadruple track keep apart: on
    // double track going opposite ways, on quadruple track on different tracks too, through a
    // junction of it where they come together or part on the right ones, and wherever one runs over
    // a flyover and the other under it.
    bool apart(int cell, const Across& one, const Across& other, int lane = 0, int other_lane = 0) const;
    // Whether a way runs on one of the two tracks of quadruple track going its way.
    bool takes_lane(int cell, const Across& way) const;
    // The track a way across a junction keeps apart on from every other way there going the same way
    // that it meets or parts from; none where there is no such way or no one track does.
    std::optional<int> natural_lane(int cell, const Across& way) const;
    Mark middle(int cell) const;
    // Whether trains going the same way keep to two tracks somewhere in a cell.
    bool laned(int cell) const { return site(cell) != nullptr && site(cell)->laned; }
    bool any_laned() const { return any_laned_; }

    // The signals into the blocks these trains hold track in, on double track only the way it is
    // held; every other signal shows clear.
    std::vector<const SignalSpot*> occupied(const std::vector<std::unique_ptr<Train>>& trains) const;

private:
    // What is known of each cell with track in it or running along its edge.
    struct Site {
        Block block;
        bool stands = false;  // plain double track no track through a corner runs beside
        bool four = false;    // quadruple track running on as such at both ends
        bool laned = false;   // trains going the same way keep to two tracks somewhere in it
        std::vector<Link> doubled, laned_ways, laned_corners;
        Mark middle;
        std::vector<std::pair<Link, bool>> levels;  // whether each way runs over a flyover
        bool has_over = false;
        Link over;
        Block over_block;
        bool over_stands = false;
    };
    const Site* site(int cell) const {
        const int found = places_[static_cast<std::size_t>(cell)];
        return found < 0 ? nullptr : &sites_[static_cast<std::size_t>(found)];
    }
    Site& made(int cell);
    static bool among(const std::vector<Link>& links, const Link& link);
    static bool turns_apart(const Site& site, const Across& one, const Across& other);
    static bool branches_apart(const Site& site, const Across& one, const Across& other, int lane, int other_lane);

    const Grid& grid_;
    int version_;
    bool guided_;
    std::vector<int> places_;
    std::vector<Site> sites_;
    std::vector<SignalSpot> spots_;
    bool any_laned_ = false;
};

}  // namespace rail
