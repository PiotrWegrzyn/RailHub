#include "signals.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>

#include "../sums.hpp"

namespace rail {

namespace {

constexpr double ENDLESS = std::numeric_limits<double>::infinity();

Point middle_of(Point a, Point b) { return {(a.x + b.x) / 2, (a.y + b.y) / 2}; }

// A set of cells in the order Python goes through one, which the two cells beside a corner are kept
// in: which of them a train is said to wait for first depends on it.
class PythonSet {
public:
    PythonSet() : table_(8) {}
    explicit PythonSet(const std::vector<Cell>& cells) : PythonSet() {
        for (const Cell cell : cells) add(cell);
    }
    PythonSet both(const PythonSet& other) const {
        const bool mine = other.used_ > used_;
        const PythonSet &through = mine ? *this : other, &in = mine ? other : *this;
        PythonSet found;
        for (const auto& slot : through.table_)
            if (slot && in.table_[in.place_of(*slot)]) found.add(*slot);
        return found;
    }
    std::vector<Cell> cells() const {
        std::vector<Cell> found;
        for (const auto& slot : table_)
            if (slot) found.push_back(*slot);
        return found;
    }

private:
    static std::uint64_t hash_of(Cell cell) {
        constexpr std::uint64_t P1 = 11400714785074694791u, P2 = 14029467366897019727u, P5 = 2870177450012600261u;
        std::uint64_t acc = P5;
        for (const int part : {cell.row, cell.col}) {
            acc += static_cast<std::uint64_t>(static_cast<std::int64_t>(part == -1 ? -2 : part)) * P2;
            acc = (acc << 31) | (acc >> 33);
            acc *= P1;
        }
        return acc + (2 ^ (P5 ^ 3527539u));
    }
    // The slot a cell stands in, or the empty one it would go to.
    std::size_t place_of(Cell cell) const {
        const std::size_t mask = table_.size() - 1;
        const std::uint64_t hash = hash_of(cell);
        std::uint64_t perturb = hash;
        std::size_t at = static_cast<std::size_t>(hash) & mask;
        for (;;) {
            const std::size_t near = at + 9 <= mask ? 9 : 0;
            for (std::size_t k = at; k <= at + near; ++k)
                if (!table_[k] || *table_[k] == cell) return k;
            perturb >>= 5;
            at = static_cast<std::size_t>(at * 5 + 1 + perturb) & mask;
        }
    }
    void add(Cell cell) {
        const std::size_t at = place_of(cell);
        if (table_[at]) return;
        table_[at] = cell;
        ++used_;
        if (used_ * 5 < (table_.size() - 1) * 3) return;
        std::size_t size = 8;
        while (size <= used_ * 4) size <<= 1;
        std::vector<std::optional<Cell>> before(size);
        before.swap(table_);
        for (const auto& slot : before)
            if (slot) table_[place_of(*slot)] = slot;
    }

    std::vector<std::optional<Cell>> table_;
    std::size_t used_ = 0;
};

bool standing(const Train& train) {
    return train.path && train.giving_way != nullptr && train.stood >= gaps().ring_wait - gaps().same;
}

bool touches(const Claim& claim) { return claim.pass.end - claim.pass.start < gaps().same; }

Pass crossing_of(const Claim& claim) {
    Pass found = claim.pass;
    found.touch = touches(claim);
    return found;
}

Point way_from(Point a, Point b) { return {b.x - a.x, b.y - a.y}; }

}  // namespace

bool leaving(const Train& train) { return train.cleared - gaps().signal > train.along + gaps().same; }

const std::vector<Pass>& passes(Network& network, const Way& way) {
    const int version = network.built().railway_version();
    if (way.crossings && way.crossings_for == version) return *way.crossings;
    const Grid& grid = network.grid();
    const std::vector<Point>& path = way.points;
    const std::vector<double>& places = way.ends();
    auto found = std::make_shared<std::vector<Pass>>();
    std::optional<Cell> before;
    std::size_t first = 0;
    while (first + 1 < path.size()) {
        const Cell cell = network.cell_at(middle_of(path[first], path[first + 1]));
        std::size_t last = first + 1;
        while (last + 1 < path.size() && network.cell_at(middle_of(path[last], path[last + 1])) == cell) ++last;
        if (before) {
            const std::vector<Cell> near = grid.neighbours(*before);
            if (std::find(near.begin(), near.end(), cell) == near.end()) {
                const Mark entry = mark_of(path[first - 1]), exit = mark_of(path[first + 1]);
                for (const Cell flank : PythonSet(near).both(PythonSet(grid.neighbours(cell))).cells())
                    found->push_back({grid.flat(flank), places[first], places[first], entry, exit, true, 0});
            }
        }
        before = cell;
        if (!network.in_stop(middle_of(path[first], path[first + 1])))
            found->push_back({grid.flat(cell), places[first], places[last], mark_of(path[first]), mark_of(path[last]), false, 0});
        first = last;
    }
    way.crossings = std::move(found);
    way.crossings_for = version;
    return *way.crossings;
}

// ---- a train's course

Course::Course(const Blocks& blocks, WayPtr way, std::shared_ptr<const std::vector<Pass>> passed, double long_)
    : path(std::move(way)), crossed(std::move(passed)), crossings(*crossed), length(long_), blocks_(blocks), version_(blocks.version()) {
    for (const Point& one : path->points) points.push_back(mark_of(one));
    held_.reserve(crossings.size());
    stands_.reserve(crossings.size());
    for (const Pass& one : crossings) {
        held_.push_back(blocks.block_at(one.cell, across(one)));
        stands_.push_back(blocks.stands_on(one.cell, across(one)));
        if (one.touch) continue;
        entered_.push_back(one.start);
        left_.push_back(one.end);
    }
    bool any = false;
    double end = 0.0;
    Block block;
    for (std::size_t k = 0; k < crossings.size(); ++k) {
        const Pass& one = crossings[k];
        if (one.touch) continue;
        const bool out = !any || end < one.start - gaps().same;
        const bool signal = out || held_[k] != block;
        any = true;
        end = one.end;
        block = held_[k];
        if (signal) signals.push_back({one.start, out || on_double(one.start - length, one.start)});
    }
}

std::pair<std::size_t, std::size_t> Course::between(double start, double stop) const {
    const auto at = [&](double place) {
        return static_cast<std::size_t>(std::lower_bound(crossings.begin(), crossings.end(), place - gaps().same,
                                                         [](const Pass& one, double along) { return one.start < along; }) -
                                        crossings.begin());
    };
    const std::size_t from = at(start);
    return {from, std::max(from, at(stop))};
}

bool Course::on_double(double start, double stop) const {
    for (std::size_t k = 0; k < crossings.size(); ++k) {
        const Pass& one = crossings[k];
        if (!one.touch && one.end > start + gaps().same && one.start < stop - gaps().same && !stands_[k]) return false;
    }
    return true;
}

double Course::last_into(int cell, Mark entry) const {
    double last = -ENDLESS;
    for (const Pass& one : crossings)
        if (one.cell == cell && one.entry == entry) last = std::max(last, one.end);
    return last;
}

std::shared_ptr<const WayOn> Course::way_on(double signal) {
    const auto [kept, fresh] = ways_on_.try_emplace(signal);
    if (fresh) {
        if (auto way = find_way_on(signal)) {
            auto on = std::make_shared<WayOn>();
            for (const Pass& one : *way) on->across[one.cell].push_back(across(one));
            on->way = std::move(*way);
            kept->second = std::move(on);
        }
    }
    return kept->second;
}

std::optional<std::vector<Pass>> Course::find_way_on(double signal) const {
    const double tail = signal - length + gaps().same, ahead = signal - gaps().same;
    std::optional<Block> line;
    bool ends_here = false;
    for (std::size_t k = 0; k < crossings.size(); ++k) {
        const Pass& one = crossings[k];
        if (one.touch) continue;
        ends_here = ends_here || std::fabs(one.end - signal) < gaps().same;
        if (one.end <= tail || one.start >= ahead) continue;
        if (line && *line != held_[k]) return std::nullopt;
        line = held_[k];
    }
    if (!line || line->kind != Block::Kind::SINGLE || !ends_here) return std::nullopt;
    std::vector<Pass> way;
    bool any = false;
    double end = 0.0;
    Block block;
    for (std::size_t k = 0; k < crossings.size(); ++k) {
        const Pass& one = crossings[k];
        if (one.start < signal - gaps().same) continue;
        if (one.touch) {
            way.push_back(one);
            continue;
        }
        if (held_[k] == *line) return std::nullopt;
        const bool changes = !any || held_[k] != block || end < one.start - gaps().same;
        any = true;
        end = one.end;
        block = held_[k];
        if (changes && one.start > signal + gaps().same && on_double(one.start - length, one.start)) return way;
        way.push_back(one);
    }
    return way;
}

double Course::station_entry(double along) const {
    const auto entered = std::upper_bound(entered_.begin(), entered_.end(), along - gaps().same) - entered_.begin();
    if (entered == 0) return 0.0;
    const double left = left_[static_cast<std::size_t>(entered - 1)];
    return left > along - gaps().same ? -ENDLESS : left;
}

// ---- the moment

const Blocks& Signals::blocks() {
    const Constructions& built = network_.built();
    if (!blocks_ || blocks_->version() != built.railway_version())
        blocks_ = std::make_unique<Blocks>(network_.grid(), built, guided_);
    return *blocks_;
}

Course& Signals::course(Train& train) {
    const double length = train.length();
    if (!train.course || !train.course->holds_for(*blocks_, train.path, length)) {
        passes(network_, *train.path);
        train.course = std::make_unique<Course>(*blocks_, train.path, train.path->crossings, length);
    }
    return *train.course;
}

bool Signals::here(const Train* train) const {
    return train != nullptr && train->place >= 0 && static_cast<std::size_t>(train->place) < trains_.size() &&
           trains_[static_cast<std::size_t>(train->place)] == train;
}

int Signals::order_of(const Train& train) const { return here(&train) ? train.place : 0; }

void Signals::begin(const std::vector<Train*>& trains) {
    trains_ = trains;
    blocks();
    held_.resize(static_cast<std::size_t>(network_.grid().count()));
    for (const int cell : touched_) held(cell).clear();
    touched_.clear();
    waiting_.clear();
    kept_.clear();
    leaving_.clear();
    short_.clear();
    no_room_ = false;
    for (std::size_t k = 0; k < trains_.size(); ++k) trains_[k]->place = static_cast<int>(k);
    for (Train* train : trains_)
        if (train->path && train->path->points.size() > 1 && train->along < train->length() + gaps().follow)
            leaving_.emplace_back(course(*train).points.front(), train);
    loose_.clear();
    for (Train* train : trains_) {
        if (!train->path || train->claims_for != train->path) {
            train->claims.clear();
            train->cleared = 0.0;
            train->asked = 0;
            train->claims_for = train->path;
            if (train->path && train->along > 0) {
                loose_.push_back(train);
                continue;
            }
        }
        for (const Claim& claim : train->claims) hold(*train, claim);
    }
    for (Train* train : loose_) take_ground(*train);
    for (Train* train : trains_)
        if (train->path && !train->claims.empty() && train->cleared < train->path->length() - gaps().same)
            keep_way_on(*train, train->cleared);
}

void Signals::keep_way_on(Train& train, double signal) {
    const auto way = course(train).way_on(signal);
    if (way && !way->way.empty()) kept_.push_back({&train, way});
}

bool Signals::blocked(const Train& train, int cell, const Across& way) const {
    const auto& holds = held(cell);
    if (holds.empty()) return false;
    const int lanes = blocks_->takes_lane(cell, way) ? 2 : 1;
    for (int lane = 0; lane < lanes; ++lane)
        if (std::none_of(holds.begin(), holds.end(), [&](const Held& one) {
                return one.train != &train && !blocks_->apart(cell, way, one.way, lane, one.lane);
            }))
            return false;
    return true;
}

bool Signals::short_of_room(const Train& train) const {
    return std::find(short_.begin(), short_.end(), &train) != short_.end();
}

void Signals::hold(Train& train, const Claim& claim) {
    if (claim.soft) return;
    auto& holds = held(claim.pass.cell);
    if (holds.empty()) touched_.push_back(claim.pass.cell);
    holds.push_back({&train, across(claim.pass), claim.pass.start, claim.pass.lane});
}

void Signals::let_go(Train& train, const Claim& claim) {
    if (claim.soft) return;
    auto& holds = held(claim.pass.cell);
    const auto found = std::find_if(holds.begin(), holds.end(), [&](const Held& one) {
        return one.train == &train && one.way == across(claim.pass) && one.lane == claim.pass.lane;
    });
    if (found != holds.end()) holds.erase(found);
}

// A train other than this one holding track in the cell that this way across it can't share; with
// `follow`, a train ahead of it going the same way can; with `taken`, one that has not come to the
// cell gives it up.
Train* Signals::holder(Train& train, const Pass& crossing, bool follow, bool taken) {
    const Across way = across(crossing);
    for (const Held& one : held(crossing.cell)) {
        if (one.train == &train || blocks_->apart(crossing.cell, way, one.way, crossing.lane, one.lane)) continue;
        if (taken && one.train->along < one.start - gaps().same) continue;
        if (follow) {
            const double offset = crossing.start - one.start;
            if (way == one.way && crossing.lane == one.lane &&
                leads(*one.train, train, offset + one.train->along - train.along, offset))
                continue;
            if (behind_on(train, crossing, *one.train, one.way, one.start)) continue;
        }
        return one.train;
    }
    return nullptr;
}

// How far along its path a train may run behind another ahead of it that shares only one end of its
// way across this cell going the same way: one parting from its way there, on the track up to the
// cell's middle, or one joining it, on the track from the middle on. Nothing for any other train, and
// for one whose way is not set far enough for its tail to leave that track, as it might stand there.
std::optional<double> Signals::behind_on(Train& train, const Pass& crossing, Train& other, const Across& way, double start) {
    const bool parting = way.entry == crossing.entry && way.exit != crossing.exit;
    const bool joining = way.exit == crossing.exit && way.entry != crossing.entry;
    if (!(parting || joining) || crossing.touch) return std::nullopt;
    const auto claim = std::find_if(other.claims.begin(), other.claims.end(), [&](const Claim& one) {
        return one.pass.cell == crossing.cell && across(one.pass) == way;
    });
    if (claim == other.claims.end()) return std::nullopt;
    const double end = claim->pass.end;
    const Point middle = blocks_->middle(crossing.cell).point();
    const double into = distance(way.entry.point(), middle), out = distance(middle, way.exit.point());
    const double theirs = start + (into + out > gaps().same ? into / (into + out) : 0.5) * (end - start);
    // Measured at the cell's edge the two ways share, so that of two trains level there each judges
    // the same one ahead.
    const double offset = parting ? crossing.start - start : crossing.end - end;
    const double shared_theirs = parting ? start : theirs, shared_mine = parting ? crossing.start : theirs + offset;
    if (!leads(other, train, offset + other.along - train.along, offset)) return std::nullopt;
    const double long_ = other.length();
    if (other.cleared - gaps().signal - long_ < theirs - gaps().same) return std::nullopt;
    const double tail = other.along - long_;
    if (parting ? tail >= theirs - gaps().same : tail >= end - gaps().same) return ENDLESS;
    return shared_mine + std::max(0.0, tail - shared_theirs) - gaps().follow;
}

Signals::Leaders Signals::going_my_way(Train& train, const Pass& crossing) const {
    Leaders found;
    for (const Held& one : held(crossing.cell)) {
        if (one.train == &train || !(one.way == across(crossing)) || one.lane != crossing.lane) continue;
        const double offset = crossing.start - one.start;
        if (leads(*one.train, train, offset + one.train->along - train.along, offset)) join(found, {{one.train, offset}});
    }
    return found;
}

// Whether a train `lead` further along than another is ahead of it: where they are level, the one
// whose way is set further, or if neither's is, the earlier among the trains.
bool Signals::leads(const Train& other, const Train& train, double lead, double offset) const {
    if (std::fabs(lead) > gaps().same) return lead > 0;
    const double further = offset + other.cleared - train.cleared;
    if (std::fabs(further) > gaps().same) return further > 0;
    return order_of(other) < order_of(train);
}

void Signals::join(Leaders& leaders, const Leaders& more) {
    for (const Leader& one : more) {
        const auto known = std::find_if(leaders.begin(), leaders.end(), [&](const Leader& each) { return each.train == one.train; });
        if (known == leaders.end())
            leaders.push_back(one);
        else
            known->offset = one.offset;
    }
}

// Whether a train following these would stand clear of all but trains following it wherever they
// all stopped: each as far as its way is set, or close behind the one before.
bool Signals::clear_behind(Train& train, double stop, const Leaders& leaders) {
    const double at = stood_behind(stop, leaders);
    if (at >= stop - gaps().same) return true;
    return at > train.along && clear_at(course(train), at);
}

double Signals::stood_behind(double stop, const Leaders& leaders) const {
    Leaders inward = leaders;
    std::stable_sort(inward.begin(), inward.end(), [](const Leader& a, const Leader& b) {
        return a.train->along + a.offset > b.train->along + b.offset;
    });
    double at = stop;
    const Train* before = nullptr;
    for (const Leader& one : inward) {
        if (one.train->cleared >= one.train->path->length() - gaps().same) continue;
        if (before != nullptr) at -= before->length() + gaps().follow;
        at = std::min(at, one.train->cleared + one.offset - gaps().signal);
        before = one.train;
    }
    if (before != nullptr) at -= before->length() + gaps().follow;
    return at;
}

// Whether a train setting off from a stop would come out of it whole wherever the trains ahead of it
// on the way set for it stopped.
bool Signals::comes_out(Train& train) {
    const double length = train.path->length();
    const double stop = train.cleared >= length - gaps().same ? length : train.cleared - gaps().signal;
    Leaders leaders;
    for (const Claim& claim : train.claims) join(leaders, going_my_way(train, claim.pass));
    return stood_behind(stop, leaders) >= train.length() - gaps().same;
}

void Signals::take_ground(Train& train) {
    const double tail = train.along - train.length();
    train.cleared = train.along;
    for (const Pass& one : passes(network_, *train.path)) {
        if (one.end <= tail || one.start >= train.along) continue;
        const Claim claim{one, holder(train, one) != nullptr};
        train.claims.push_back(claim);
        hold(train, claim);
        train.cleared = std::max(train.cleared, one.end);
    }
}

Train* Signals::let_on(Train& train, int ask, double reach) {
    const double length = train.path->length();
    while (train.cleared < length - gaps().same && train.cleared - std::max(train.along, reach) <= gaps().sight)
        if (Train* found = let_on_stretch(train, ask, length)) return found;
    return nullptr;
}

Train* Signals::let_on_stretch(Train& train, int ask, double length) {
    Course& own = course(train);
    const double stop = stand(train, own, length);
    const auto [from, to] = own.between(train.cleared, stop);
    std::vector<Pass> wanted(own.crossings.begin() + static_cast<std::ptrdiff_t>(from),
                             own.crossings.begin() + static_cast<std::ptrdiff_t>(to));
    const auto laned = [&](const Pass& one) { return blocks_->takes_lane(one.cell, across(one)); };
    Train* found = nullptr;
    bool no_room = false;
    int count = 1;
    const std::array<int, 2> lanes = lanes_for(train, wanted, count);
    for (int k = 0; k < count; ++k) {
        const int lane = lanes[static_cast<std::size_t>(k)];
        std::vector<Pass> on_lane = wanted;
        bool any = false;
        for (Pass& one : on_lane)
            if (laned(one)) {
                one.lane = lane;
                any = true;
            }
        Train* off = kept_off(train, own, stop, on_lane);
        if (off == nullptr) {
            std::erase(short_, &train);
            for (const Pass& one : on_lane) {
                train.claims.push_back({one, false});
                hold(train, train.claims.back());
            }
            train.cleared = stop;
            train.asked = 0;
            if (any) train.lane = lane;
            if (stop < length - gaps().same) keep_way_on(train, stop);
            return nullptr;
        }
        if (found == nullptr) {
            found = off;
            no_room = no_room_;
        }
    }
    std::erase(short_, &train);
    if (no_room) short_.push_back(&train);
    if (train.asked == 0) train.asked = ask;
    waiting_.push_back({&train, std::move(wanted)});
    return found;
}

// The tracks of quadruple track a train tries in turn for the way it wants: one no train going its
// way runs on first, of two alike the one a junction on the way leaves room beside, then the fast
// one for an express or a regional unit and the slow one for any other.
std::array<int, 2> Signals::lanes_for(Train& train, const std::vector<Pass>& wanted, int& count) const {
    if (std::none_of(wanted.begin(), wanted.end(), [&](const Pass& one) { return blocks_->takes_lane(one.cell, across(one)); })) {
        count = 1;
        return {FAST_LANE, FAST_LANE};
    }
    count = 2;
    const int first = train.engine->travellers_only() ? FAST_LANE : SLOW_LANE, second = 1 - first;
    std::optional<int> natural;
    for (const Pass& one : wanted)
        if ((natural = blocks_->natural_lane(one.cell, across(one)))) break;
    const auto rank = [&](int lane) { return std::pair(taken(train, wanted, lane), natural && *natural != lane); };
    if (rank(second) < rank(first)) return {second, first};
    return {first, second};
}

bool Signals::taken(const Train& train, const std::vector<Pass>& wanted, int lane) const {
    return std::any_of(wanted.begin(), wanted.end(), [&](const Pass& crossing) {
        if (!blocks_->takes_lane(crossing.cell, across(crossing))) return false;
        const auto& holds = held(crossing.cell);
        return std::any_of(holds.begin(), holds.end(), [&](const Held& one) {
            return one.train != &train && one.way == across(crossing) && one.lane == lane;
        });
    });
}

// The train that keeps this one from being set the way it wants, if one does.
Train* Signals::kept_off(Train& train, Course& own, double stop, const std::vector<Pass>& wanted) {
    // The trains going its way that it would follow onto track they hold: it may not be set a way
    // past where theirs is set.
    Leaders leaders;
    for (const Claim& claim : train.claims) {
        if (!shared(train, claim.pass.cell)) continue;
        const Pass crossing = crossing_of(claim);
        still_ahead(leaders, crossing);
        join(leaders, going_my_way(train, crossing));
    }
    for (const Pass& crossing : wanted) {
        if (leaders.empty() && !shared(train, crossing.cell)) continue;
        still_ahead(leaders, crossing);
        still_coming(leaders, crossing);
        Train* found = holder(train, crossing, true, train.first);
        const Leaders alongside = going_my_way(train, crossing);
        if (found == nullptr) found = not_set_on(train, crossing, leaders, alongside);
        if (found != nullptr) return found;
        join(leaders, alongside);
    }
    no_room_ = false;
    if (!leaders.empty() && !clear_behind(train, stop, leaders)) {
        no_room_ = true;
        return std::max_element(leaders.begin(), leaders.end(), [](const Leader& a, const Leader& b) {
                   return a.train->along + a.offset < b.train->along + b.offset;
               })->train;
    }
    if (!kept_.empty()) {
        std::vector<Pass> standing_on;
        if (leaders.empty())
            for (const Pass& one : own.crossings)
                if (one.end > stop - own.length + gaps().same && one.start < stop - gaps().same) standing_on.push_back(one);
        const std::vector<Pass>& ground = leaders.empty() ? standing_on : wanted;
        const bool arriving = stop >= train.path->length() - gaps().same;
        for (const Kept& one : kept_) {
            if (one.train == &train || !crosses(ground, *one.way)) continue;
            if (!(arriving && leaders.empty() && ends_with(*one.train, *one.way))) return one.train;
        }
    }
    if (train.first) {
        for (const Pass& crossing : wanted) {
            Train* found = holder(train, crossing, true);
            while (found != nullptr && give_way(*found, crossing)) found = holder(train, crossing, true);
        }
        return nullptr;
    }
    return queued_before(train, wanted);
}

// One of the trains a train follows up to a cell whose way is not set on across it, neither its own
// way nor one parting from it there far enough for its tail to leave the track they share.
Train* Signals::not_set_on(Train& train, const Pass& crossing, const Leaders& leaders, const Leaders& alongside) {
    for (const Leader& one : leaders) {
        if (std::any_of(alongside.begin(), alongside.end(), [&](const Leader& each) { return each.train == one.train; })) continue;
        const auto& holds = held(crossing.cell);
        if (std::none_of(holds.begin(), holds.end(), [&](const Held& each) {
                return each.train == one.train && behind_on(train, crossing, *one.train, each.way, each.start);
            }))
            return one.train;
    }
    return nullptr;
}

// Leaves out the trains set the way across this cell of quadruple track on its other track with all
// of them on it: from there the two run side by side.
void Signals::still_ahead(Leaders& leaders, const Pass& crossing) const {
    if (leaders.empty() || !blocks_->takes_lane(crossing.cell, across(crossing))) return;
    const auto& holds = held(crossing.cell);
    std::erase_if(leaders, [&](const Leader& one) {
        return std::any_of(holds.begin(), holds.end(), [&](const Held& each) {
            return each.train == one.train && each.way == across(crossing) && each.lane != crossing.lane &&
                   each.train->along - each.train->length() >= each.start - gaps().same;
        });
    });
}

// Leaves out the trains whose way left this one's before the crossing, as where they turned off.
void Signals::still_coming(Leaders& leaders, const Pass& crossing) {
    std::erase_if(leaders, [&](const Leader& one) {
        return !(course(*one.train).last_into(crossing.cell, crossing.entry) > one.train->along - one.train->length() + gaps().same);
    });
}

// Whether a train's path ends where this way on of it does: a train coming to the end of its path
// there gives up all its track as it gets in, so it may stand on that way as it does.
bool Signals::ends_with(Train& train, const WayOn& way) {
    if (!train.path) return true;
    const std::vector<Pass>& all = course(train).crossings;
    return all.empty() || all.back().start <= way.way.back().start + gaps().same;
}

bool Signals::crosses(const std::vector<Pass>& wanted, const WayOn& way) const {
    return std::any_of(wanted.begin(), wanted.end(), [&](const Pass& crossing) {
        const auto theirs = way.across.find(crossing.cell);
        return theirs != way.across.end() && std::any_of(theirs->second.begin(), theirs->second.end(), [&](const Across& other) {
                   return !blocks_->apart(crossing.cell, across(crossing), other);
               });
    });
}

// Whether another train holds track in the cell, or this one more than once.
bool Signals::shared(const Train& train, int cell) const {
    const auto& holds = held(cell);
    return !holds.empty() && (holds.size() > 1 || holds.front().train != &train);
}

// Takes from another train the way set for it from the cell a train put first wants on, unless it
// has already come to it. Whether it did.
bool Signals::give_way(Train& other, const Pass& crossing) {
    double back = ENDLESS;
    for (const Claim& claim : other.claims)
        if (claim.pass.cell == crossing.cell && !claim.soft) back = std::min(back, claim.pass.start);
    if (std::isinf(back) || other.along > back - gaps().same) return false;
    const std::vector<Claim> before = std::move(other.claims);
    other.claims.clear();
    for (const Claim& claim : before) {
        if (claim.pass.start >= back - gaps().same)
            let_go(other, claim);
        else
            other.claims.push_back(claim);
    }
    other.cleared = std::max(other.along, back - gaps().signal);
    return true;
}

// A train that asked before this one and still waits for track this one wants: unless this one holds
// track that train waits for, or that train waits, through others, on this one, or could not go now
// anyway.
Train* Signals::queued_before(Train& train, const std::vector<Pass>& wanted) {
    const auto mine = [&](int cell) -> const Pass* {
        for (auto one = wanted.rbegin(); one != wanted.rend(); ++one)
            if (one->cell == cell) return &*one;
        return nullptr;
    };
    const auto holding = [&](int cell) {
        return std::any_of(train.claims.begin(), train.claims.end(), [&](const Claim& one) { return one.pass.cell == cell; });
    };
    for (const Waiting& one : waiting_) {
        if (std::any_of(one.way.begin(), one.way.end(), [&](const Pass& each) { return holding(each.cell); }) ||
            waits_on(*one.train, train))
            continue;
        if (held_up(*one.train, one.way, train, wanted)) continue;
        for (const Pass& crossing : one.way) {
            const Pass* own = mine(crossing.cell);
            if (own != nullptr && !blocks_->apart(crossing.cell, across(*own), across(crossing))) return one.train;
        }
    }
    return nullptr;
}

// Whether a train waiting for this way could not be let on now anyway, as a third train holds track
// of it, on none of the cells this one wants: the track goes to a train that can go instead, but not
// to one that would follow the train in the way onto its track.
bool Signals::held_up(Train& other, const std::vector<Pass>& theirs, Train& train, const std::vector<Pass>& wanted) {
    for (const Pass& crossing : theirs) {
        const Train* found = holder(other, crossing);
        if (found == nullptr || found == &train) continue;
        if (std::none_of(wanted.begin(), wanted.end(), [&](const Pass& one) {
                const auto& holds = held(one.cell);
                return std::any_of(holds.begin(), holds.end(), [&](const Held& each) { return each.train == found; });
            }))
            return true;
    }
    return false;
}

// Whether a train waits on another, through the trains each waits for in turn.
bool Signals::waits_on(const Train& other, const Train& train) {
    std::vector<const Train*> seen = {&other};
    const Train* next = other.giving_way;
    while (next != nullptr && std::find(seen.begin(), seen.end(), next) == seen.end()) {
        if (next == &train) return true;
        seen.push_back(next);
        next = here(next) ? next->giving_way : nullptr;
    }
    return false;
}

// Whether a train standing with its front this far along its way stands clear of all but trains
// following it: in a station, or with all of it on plain double track.
bool Signals::clear_at(const Course& own, double stop) const {
    const bool in_station = std::none_of(own.crossings.begin(), own.crossings.end(), [&](const Pass& one) {
        return !one.touch && one.start + gaps().same < stop && stop < one.end + gaps().same;
    });
    return in_station || own.on_double(stop - own.length, stop);
}

double Signals::stand(Train& train, Course& own, double length) {
    const double past = train.cleared + gaps().same;
    for (const Course::Signal& signal : own.signals)
        if (signal.along > past && (signal.clear || line_end(train, own, signal.along))) return signal.along;
    return length;
}

// Whether the train could stand at this signal at the end of a single line: only while no other
// train holds any of the way on from there, nor keeps it for itself so.
bool Signals::line_end(Train& train, Course& own, double signal) {
    const auto on = own.way_on(signal);
    if (!on) return false;
    if (std::any_of(on->way.begin(), on->way.end(), [&](const Pass& one) { return holder(train, one) != nullptr; })) return false;
    return std::none_of(kept_.begin(), kept_.end(), [&](const Kept& one) { return one.train != &train && crosses(on->way, *one.way); });
}

void Signals::leave(Train& train) {
    if (!train.path) {
        for (const Claim& claim : train.claims) let_go(train, claim);
        train.claims.clear();
        train.cleared = 0.0;
        train.asked = 0;
        return;
    }
    double tail = train.along - train.length();
    if (train.pace <= 0) tail = std::max(tail, course(train).station_entry(train.along));
    std::erase_if(train.claims, [&](const Claim& claim) {
        if (claim.pass.end > tail + gaps().same) return false;
        let_go(train, claim);
        return true;
    });
}

std::vector<Train*> Signals::untie() {
    std::vector<Train*> gave;
    std::vector<char> done(trains_.size());
    std::vector<int> seen(trains_.size(), -1);
    for (Train* start : trains_) {
        std::vector<Train*> chain;
        Train* train = start;
        while (train != nullptr && !done[static_cast<std::size_t>(train->place)] && seen[static_cast<std::size_t>(train->place)] < 0) {
            seen[static_cast<std::size_t>(train->place)] = static_cast<int>(chain.size());
            chain.push_back(train);
            train = standing(*train) && here(train->giving_way) ? trains_[static_cast<std::size_t>(train->giving_way->place)] : nullptr;
        }
        const int back = train == nullptr ? -1 : seen[static_cast<std::size_t>(train->place)];
        for (const Train* one : chain) {
            done[static_cast<std::size_t>(one->place)] = 1;
            seen[static_cast<std::size_t>(one->place)] = -1;
        }
        if (back < 0) continue;
        const std::vector<Train*> ring(chain.begin() + back, chain.end());
        Train* giver = nullptr;
        for (Train* one : ring) {
            if (std::none_of(one->claims.begin(), one->claims.end(),
                             [&](const Claim& claim) { return claim.pass.start > one->along + gaps().same && !claim.soft; }))
                continue;
            if (giver == nullptr || one->waited < giver->waited || (one->waited == giver->waited && one->place > giver->place))
                giver = one;
        }
        if (giver == nullptr) continue;
        give_back(*giver);
        giver->gave_way_to.clear();
        for (const Train* one : ring)
            if (one != giver) giver->gave_way_to.push_back(one->name);
        gave.push_back(giver);
    }
    return gave;
}

void Signals::give_back(Train& train) {
    double back = ENDLESS;
    std::erase_if(train.claims, [&](const Claim& claim) {
        if (claim.pass.start <= train.along + gaps().same) return false;
        back = std::min(back, claim.pass.start);
        let_go(train, claim);
        return true;
    });
    train.cleared = std::max(train.along, back - gaps().signal);
    train.asked = 0;
    train.first = false;
}

std::pair<double, Train*> Signals::limit(Train& train) {
    const double length = train.path->length();
    double least = train.cleared >= length - gaps().same ? length : train.cleared - gaps().signal;
    Train* ahead = nullptr;
    for (const Claim& claim : train.claims) {
        const int cell = claim.pass.cell;
        if (!shared(train, cell)) continue;
        const Across way = across(claim.pass);
        for (const Held& one : held(cell)) {
            if (one.train == &train || blocks_->apart(cell, way, one.way, claim.pass.lane, one.lane)) continue;
            Train& other = *one.train;
            if (!(one.way == way)) {
                const auto at = behind_on(train, crossing_of(claim), other, one.way, one.start);
                if (at && *at < least) least = *at, ahead = &other;
                continue;
            }
            if (one.lane != claim.pass.lane) continue;
            const double offset = claim.pass.start - one.start, front = offset + other.along;
            if (!leads(other, train, front - train.along, offset)) continue;
            const double tail = claim.pass.start + std::max(0.0, other.along - other.length() - one.start) - gaps().follow;
            const double at = std::min(tail, front);
            if (at < least) least = at, ahead = &other;
        }
    }
    const auto [at, out] = behind_leaving(train, least);
    if (out != nullptr) least = at, ahead = out;
    return {std::max(train.along, least), ahead};
}

// How far along its path a train may run behind one going its way that sets off from a stop ahead of
// it and has not yet come out of it whole: the part of it still in the stop counts as standing back
// from where it set off, so its cars never come out where the train stands.
std::pair<double, Train*> Signals::behind_leaving(Train& train, double limit) {
    if (leaving_.empty() || train.path->points.size() < 2) return {limit, nullptr};
    const std::vector<Point>& path = train.path->points;
    const std::vector<double>& ends = train.path->ends();
    double least = limit;
    Train* found = nullptr;
    const auto from = std::lower_bound(ends.begin(), ends.end(), train.along - gaps().same) - ends.begin();
    for (std::size_t k = static_cast<std::size_t>(from); k < path.size() && ends[k] <= least + gaps().same; ++k) {
        for (const auto& [mark, setting_off] : leaving_) {
            if (setting_off == &train || !(mark == course(train).points[k]) || !leaving(*setting_off)) continue;
            Train& other = *setting_off;
            if (!leads(other, train, ends[k] + other.along - train.along, ends[k])) continue;
            const Point in = k > 0 ? way_from(path[k - 1], path[k]) : way_from(path[k], path[1]);
            const Point out = way_from(other.path->points[0], other.path->points[1]);
            if (in.x * out.x + in.y * out.y <= 0) continue;
            if (beside(train, other, ends[k]) || !comes_out(other)) continue;
            const double behind = ends[k] + other.along - other.length() - gaps().follow;
            if (behind < least) least = behind, found = &other;
        }
    }
    return {least, found};
}

// Whether a train runs beside another that sets off from a stop at this place along its path, on the
// other track of quadruple track, coming out beside it or in by the track it does not take.
bool Signals::beside(Train& train, Train& other, double at) {
    const Claim *mine = nullptr, *theirs = nullptr;
    for (const Claim& claim : train.claims)
        if (claim.pass.start >= at - gaps().same && !claim.soft) {
            mine = &claim;
            break;
        }
    for (const Claim& claim : other.claims)
        if (!claim.soft && (theirs == nullptr || claim.pass.start < theirs->pass.start)) theirs = &claim;
    if (theirs == nullptr) return false;
    if (mine == nullptr) {
        const auto lane = lane_into(train, at);
        return lane && *lane != lane_out(other, *theirs);
    }
    if (mine->pass.cell != theirs->pass.cell) return false;
    return blocks_->apart(mine->pass.cell, across(mine->pass), across(theirs->pass), mine->pass.lane, theirs->pass.lane);
}

// The track of quadruple track a train comes by into the stop at the end of its path, this far along
// it; nothing where it goes on from there or comes in by other track.
std::optional<int> Signals::lane_into(Train& train, double at) {
    if (at < train.path->length() - gaps().same) return std::nullopt;
    const std::vector<Pass>& all = course(train).crossings;
    const auto last = std::find_if(all.rbegin(), all.rend(), [](const Pass& one) { return !one.touch; });
    if (last == all.rend() || !blocks_->takes_lane(last->cell, across(*last))) return std::nullopt;
    for (const Claim& claim : train.claims)
        if (claim.pass.start >= last->start - gaps().same && !claim.soft) return claim.pass.lane;
    return train.lane;
}

// The track a train setting off from a stop stands on there: the one it goes out by, or out onto
// other track the one it came in by.
int Signals::lane_out(const Train& train, const Claim& first) const {
    return blocks_->takes_lane(first.pass.cell, across(first.pass)) ? first.pass.lane : train.lane;
}

}  // namespace rail
