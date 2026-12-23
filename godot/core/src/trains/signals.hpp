// How running trains keep out of each other's way (railroads.sim.signals, whose module notes tell the
// rules): a train runs on only on track set for it, block by block, up to where it could stand in
// no one's way but trains following it; the way is set for the trains in the order they asked, once
// no other train holds any of it; and of trains waiting on each other in a ring one gives way.
#pragma once

#include <algorithm>
#include <array>
#include <map>
#include <memory>
#include <optional>
#include <unordered_map>
#include <utility>
#include <vector>

#include "blocks.hpp"
#include "network.hpp"
#include "train.hpp"

namespace rail {

// The cells outside stations a way crosses, in order, worked out once for each way.
const std::vector<Pass>& passes(Network& network, const Way& way);

// The way on from the end of a single line a train keeps for itself, with the ways it takes across
// each cell of it.
struct WayOn {
    std::vector<Pass> way;
    std::unordered_map<int, std::vector<Across>> across;
};

// What signalling asks every frame of a train's way that stays the same as long as the train keeps
// to one path, is as long and the track is cut into the same blocks.
struct Course {
    Course(const Blocks& blocks, WayPtr path, std::shared_ptr<const std::vector<Pass>> crossings, double length);

    struct Signal {
        double along;
        bool clear;  // whether the train could stand there clear of all but trains following it
    };

    WayPtr path;
    const std::shared_ptr<const std::vector<Pass>> crossed;
    const std::vector<Pass>& crossings;
    double length;
    std::vector<Signal> signals;
    std::vector<Mark> points;

    bool holds_for(const Blocks& blocks, const WayPtr& way, double long_) const {
        return &blocks_ == &blocks && version_ == blocks.version() && path == way && length == long_;
    }
    // The crossings starting from one place along the path up to another.
    std::pair<std::size_t, std::size_t> between(double start, double stop) const;
    // Whether the train's way between these places runs only in stations and on plain double track.
    bool on_double(double start, double stop) const;
    // How far along the path the last crossing into a cell by a point ends; before it all for none.
    double last_into(int cell, Mark entry) const;
    // The way on from a signal at the end of a single line, with all of the train on that line, up to
    // where it could stand on double track or in a station, unless it comes back onto that line.
    std::shared_ptr<const WayOn> way_on(double signal);
    // How far along its path a train this far along came into the station it stands in; endlessly
    // far back while its front is on track outside stations.
    double station_entry(double along) const;

private:
    std::optional<std::vector<Pass>> find_way_on(double signal) const;

    const Blocks& blocks_;
    int version_;
    std::vector<Block> held_;       // each crossing's block
    std::vector<char> stands_;      // whether a train may stand on it
    std::vector<double> entered_, left_;  // of the crossings that are not through a corner
    std::map<double, std::shared_ptr<const WayOn>> ways_on_;
};

// The track each train holds this moment on the rails, or on the guideways above them.
class Signals {
public:
    explicit Signals(Network& network, bool guided) : network_(network), guided_(guided) {}

    // Looks at the track these trains hold as another moment begins.
    void begin(const std::vector<Train*>& trains);

    // Sets the way on for a train, a stretch at a time, while the end of the way set for it lies
    // less than a train's sight past `reach`, how far along its path it would run this moment. Returns the
    // train holding track it needs, if one keeps a stretch from being set; `ask` is the place in the
    // queue it takes if it has to wait.
    Train* let_on(Train& train, int ask, double reach);
    // Whether a train lost the way set for it as this moment began, its path being another than before.
    bool lost_way(const Train& train) const { return std::find(loose_.begin(), loose_.end(), &train) != loose_.end(); }
    // How far along its path a train may run on the way set for it, a gap short of the tail of
    // any train going its way ahead of it on track they share, with that train.
    std::pair<double, Train*> limit(Train& train);
    // Gives up the track a train's tail has left, and while it stands in a station all behind that.
    void leave(Train& train);
    // Breaks every ring of trains waiting on each other: of those holding a way set ahead of them
    // the one that has waited least gives it back and asks again. Returns those that gave way.
    std::vector<Train*> untie();

    // Whether other trains hold track in a cell this way across it can't share on any track it
    // could take there.
    bool blocked(const Train& train, int cell, const Across& way) const;
    // Whether the train waits only as there is no room for all of it to stand clear behind the
    // trains set the way ahead of it.
    bool short_of_room(const Train& train) const;
    const Blocks& blocks();

private:
    struct Held {
        Train* train;
        Across way;
        double start;
        int lane;
    };
    // A train another follows, and how much further along that one's path than its own places lie.
    struct Leader {
        Train* train;
        double offset;
    };
    using Leaders = std::vector<Leader>;
    struct Waiting {
        Train* train;
        std::vector<Pass> way;
    };
    struct Kept {
        Train* train;
        std::shared_ptr<const WayOn> way;
    };

    std::vector<Held>& held(int cell) { return held_[static_cast<std::size_t>(cell)]; }
    const std::vector<Held>& held(int cell) const { return held_[static_cast<std::size_t>(cell)]; }
    Course& course(Train& train);
    bool here(const Train* train) const;
    int order_of(const Train& train) const;

    void hold(Train& train, const Claim& claim);
    void let_go(Train& train, const Claim& claim);
    void keep_way_on(Train& train, double signal);
    void take_ground(Train& train);
    Train* let_on_stretch(Train& train, int ask, double length);
    std::array<int, 2> lanes_for(Train& train, const std::vector<Pass>& wanted, int& count) const;
    bool taken(const Train& train, const std::vector<Pass>& wanted, int lane) const;
    Train* kept_off(Train& train, Course& course, double stop, const std::vector<Pass>& wanted);
    Train* not_set_on(Train& train, const Pass& crossing, const Leaders& leaders, const Leaders& alongside);
    void still_ahead(Leaders& leaders, const Pass& crossing) const;
    void still_coming(Leaders& leaders, const Pass& crossing);
    static void join(Leaders& leaders, const Leaders& more);
    Train* holder(Train& train, const Pass& crossing, bool follow = false, bool taken = false);
    std::optional<double> behind_on(Train& train, const Pass& crossing, Train& other, const Across& way, double start);
    Leaders going_my_way(Train& train, const Pass& crossing) const;
    bool leads(const Train& other, const Train& train, double lead, double offset) const;
    bool clear_behind(Train& train, double stop, const Leaders& leaders);
    double stood_behind(double stop, const Leaders& leaders) const;
    bool comes_out(Train& train);
    bool ends_with(Train& train, const WayOn& way);
    bool crosses(const std::vector<Pass>& wanted, const WayOn& way) const;
    bool shared(const Train& train, int cell) const;
    bool give_way(Train& other, const Pass& crossing);
    Train* queued_before(Train& train, const std::vector<Pass>& wanted);
    bool held_up(Train& other, const std::vector<Pass>& theirs, Train& train, const std::vector<Pass>& wanted);
    bool waits_on(const Train& other, const Train& train);
    bool clear_at(const Course& course, double stop) const;
    double stand(Train& train, Course& course, double length);
    bool line_end(Train& train, Course& course, double signal);
    void give_back(Train& train);
    std::pair<double, Train*> behind_leaving(Train& train, double limit);
    bool beside(Train& train, Train& other, double at);
    std::optional<int> lane_into(Train& train, double at);
    int lane_out(const Train& train, const Claim& first) const;

    Network& network_;
    bool guided_;
    std::unique_ptr<Blocks> blocks_;
    std::vector<Train*> trains_;
    std::vector<std::vector<Held>> held_;  // by cell
    std::vector<int> touched_;             // the cells with anything held in them this moment
    std::vector<Waiting> waiting_;
    std::vector<Kept> kept_;
    std::vector<std::pair<Mark, Train*>> leaving_;  // set off from a stop and not yet out of it whole
    std::vector<const Train*> short_;
    std::vector<Train*> loose_;  // whose way has to be set anew
    bool no_room_ = false;
};

// Whether a train has its way set on past where it stands, free to run on.
bool leaving(const Train& train);

}  // namespace rail
