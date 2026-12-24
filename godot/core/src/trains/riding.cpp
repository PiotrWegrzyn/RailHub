#include "riding.hpp"

#include <algorithm>
#include <cmath>

namespace rail {

namespace {

// How far ahead of its middle and behind it a part stands on the rails, as a share of half its length.
constexpr double BOGIES = 0.7;
// How many stretches ahead of its front a train's line is laid out, how much further back than the
// train is long, and how far past the middle of a stop it runs on straight, in metres.
constexpr std::size_t STRETCHES_AHEAD = 4;
constexpr double SPARE = 7.0;
constexpr double INTO_STOP = 73.0;
// How far before and after the place two tracks miss each other at a train runs over from one to the
// other, for each metre they lie apart there.
constexpr double CROSSOVER = 4.0;
// How far back past the middle of its stop a part coming out of it reaches at most: short of a buffer
// stop on the far side.
constexpr double BACK_IN_STOP = 17.0;
constexpr double FAR = std::numeric_limits<double>::infinity();

double apart(const Riding::Place& a, const Riding::Place& b) { return std::hypot(b.x - a.x, b.y - a.y); }

Riding::Place between(const Riding::Place& a, const Riding::Place& b, double t) {
    return {a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.up + (b.up - a.up) * t, t < 0.5 ? a.under : b.under};
}

// How far along a path each of its points lies.
std::vector<double> lengths_of(const Path3& path) {
    std::vector<double> found = {0.0};
    for (std::size_t i = 1; i < path.size(); ++i)
        found.push_back(found.back() + std::hypot(path[i].x - path[i - 1].x, path[i].y - path[i - 1].y));
    return found;
}

// The place a share of the way along a path.
Point part_way(const Path3& path, const std::vector<double>& lengths, double share) {
    const double along = share * lengths.back();
    std::size_t k = 1;
    while (k + 1 < path.size() && lengths[k] < along) ++k;
    const double gap = lengths[k] - lengths[k - 1], t = gap > 0 ? std::clamp((along - lengths[k - 1]) / gap, 0.0, 1.0) : 1.0;
    return {path[k - 1].x + (path[k].x - path[k - 1].x) * t, path[k - 1].y + (path[k].y - path[k - 1].y) * t};
}

double run(const std::vector<Riding::Row>& rows) {
    double found = 0.0;
    for (std::size_t i = 1; i < rows.size(); ++i) found += apart(rows[i - 1].at, rows[i].at);
    return found;
}

// Bends the ends of two lines towards each other until they meet, in an easy S.
void join(std::vector<Riding::Row>& before, std::vector<Riding::Row>& after) {
    const Point gap = {after.front().at.x - before.back().at.x, after.front().at.y - before.back().at.y};
    const double aside = std::hypot(gap.x, gap.y);
    if (aside < 0.02) return;
    const auto bend = [&](std::vector<Riding::Row>& rows, bool at_end) {
        const double reach = std::min(run(rows), aside * CROSSOVER), by = at_end ? 1.0 : -1.0;
        double off = 0.0;
        Riding::Place last = at_end ? rows.back().at : rows.front().at;
        for (std::size_t i = 0; i < rows.size(); ++i) {
            Riding::Place& at = rows[at_end ? rows.size() - 1 - i : i].at;
            off += apart(last, at);
            last = at;
            if (off >= reach) break;
            const double t = (1 - off / reach) / 2, share = by * t * t * (3 - 2 * t);
            at.x += gap.x * share;
            at.y += gap.y * share;
        }
    };
    bend(before, true);
    bend(after, false);
}

// The way a line runs at its start, or where it ends.
Point way_of(const std::vector<Riding::Row>& rows, std::size_t begin, bool at_end) {
    const Riding::Place& from = at_end ? rows.back().at : rows[begin].at;
    for (std::size_t i = 1; begin + i < rows.size(); ++i) {
        const Riding::Place& to = rows[at_end ? rows.size() - 1 - i : begin + i].at;
        const double far = apart(from, to), by = at_end ? -1.0 : 1.0;
        if (far > 1e-3) return {by * (to.x - from.x) / far, by * (to.y - from.y) / far};
    }
    return {};
}

Riding::Place moved(Riding::Place at, Point way, double by) {
    at.x += way.x * by;
    at.y += way.y * by;
    return at;
}

// Whether a way turns back where one of its stretches begins.
bool turns(const Way& way, std::size_t index) {
    if (index == 0) return false;
    const Point a = way.points[index - 1], b = way.points[index], c = way.points[index + 1];
    return (b.x - a.x) * (c.x - b.x) + (b.y - a.y) * (c.y - b.y) < 0;
}

// Whether a train's way is set on past where it stands: one that has set off from a stop comes out of it.
bool leaving(const Train& train) { return train.cleared - gaps().signal > train.along + gaps().same; }

// The way a train comes out of a stop with its cars behind it on: the way it came in by, if it sets off
// on the way it came.
WayPtr came_by(const Train& train) {
    const WayPtr& came = train.came_by;
    if (!came || came->points.size() < 2 || train.path->points.size() < 2 || !leaving(train)) return nullptr;
    const Point a = came->points[came->points.size() - 2], b = came->points.back();
    const Point start = train.path->points[0], c = train.path->points[1];
    if (std::hypot(start.x - b.x, start.y - b.y) > 1e-6) return nullptr;
    return (b.x - a.x) * (c.x - b.x) + (b.y - a.y) * (c.y - b.y) > 0 ? came : nullptr;
}

}  // namespace

void Riding::keep_current() {
    const int now = built_.railway_version();
    if (version_ == now) return;
    lines_ = std::make_unique<Lines>(built_, land_, guided_);
    // How track runs in a cell follows from what it runs into there, or past a stop between them, and how high a bridge
    // lies from all of it.
    if (const auto changed = version_ < 0 ? std::nullopt : built_.railway_changed_since(version_)) {
        for (const Cell cell : *changed)
            for (const Near& near : grid_.within(cell, 2)) {
                laid_.erase(grid_.flat(near.cell));
                for (const Track& piece : built_.track_at(near.cell))
                    if (piece.bed == TrackBed::BRIDGE)
                        for (const Track& one : lines_->bridge_of(piece)) laid_.erase(grid_.flat(one.cell));
            }
    } else {
        laid_.clear();
    }
    version_ = now;
}

const std::vector<Lanes>& Riding::laid(Cell cell) {
    const auto [it, made] = laid_.try_emplace(grid_.flat(cell));
    if (made) it->second = lines_->at(cell);
    return it->second;
}

int Riding::point_at(Point off) const {
    const std::vector<Point>& steps = grid_.track_steps();
    int best = 0;
    double least = FAR;
    for (std::size_t i = 0; i < steps.size(); ++i) {
        const double gap = std::hypot(steps[i].x / 2 - off.x, steps[i].y / 2 - off.y);
        if (gap < least) {
            least = gap;
            best = static_cast<int>(i);
        }
    }
    return best;
}

Riding::Stretch Riding::stretch(const Way& way, std::size_t index) {
    const Point a = way.points[index], b = way.points[index + 1];
    Stretch found{.cell = grid_.cell_at((a.x + b.x) / 2, (a.y + b.y) / 2)};
    if (!grid_.contains(found.cell)) return found;
    const Point middle = grid_.centre(found.cell);
    const auto off = [middle](Point p) { return Point{p.x - middle.x, p.y - middle.y}; };
    const Point from = off(a), to = off(b);
    const double far = std::hypot(from.x, from.y), near = std::hypot(to.x, to.y);
    // A way worked out anew from the edge of a cell leaves its middle out.
    const bool whole = std::min(far, near) > 0.25, inward = near < far;
    const int in = whole || inward ? point_at(from) : -1, out = whole || !inward ? point_at(to) : -1;
    const auto set = [&](const Lanes& piece) {
        found.piece = &piece;
        found.in = in < 0 ? -1 : piece.piece.ends[0] == in ? 0 : 1;
        found.out = out < 0 ? -1 : piece.piece.ends[0] == out ? 0 : 1;
    };
    const std::vector<Lanes>& here = laid(found.cell);
    if (built_.is_stop(found.cell)) {
        if (!here.empty() && (in < 0 || here.front().piece.ends_at(in)) && (out < 0 || here.front().piece.ends_at(out)))
            set(here.front());
        return found;
    }
    int one = in, other = out;
    if (in < 0 && index > 0) one = point_at(off(way.points[index - 1]));
    if (out < 0 && index + 2 < way.points.size()) other = point_at(off(way.points[index + 2]));
    for (const Lanes& piece : here)
        if (one >= 0 && other >= 0 && piece.piece.ends_at(one) && piece.piece.other_end(one) == other) set(piece);
    return found;
}

int Riding::track_of(const Lanes& piece, bool forward, int lane) {
    if (piece.piece.width == TrackWidth::QUADRUPLE) return forward ? 2 + lane : 1 - lane;
    return piece.piece.width == TrackWidth::DOUBLE && forward ? 1 : 0;
}

// How far to the right of the way it goes a train on one of a piece's tracks rides at an end of it.
double Riding::side(const Lanes& piece, int track, int end, bool forward) const {
    const Path3& path = piece.paths[static_cast<std::size_t>(track)];
    const Spot3& spot = end == 0 ? path.front() : path.back();
    const Point step = grid_.track_steps()[static_cast<std::size_t>(piece.piece.ends[static_cast<std::size_t>(end)])];
    const double out = end == 0 ? -1.0 : 1.0, far = std::hypot(step.x, step.y);
    const Point way = {out * step.x / far, out * step.y / far};
    const double found = -way.y * spot.x + way.x * spot.y;
    return forward ? found : -found;
}

int Riding::lane_at(const Way& way, std::size_t index, const Lanings& lanes) const {
    if (lanes.cells.empty()) return lanes.rest;
    const auto held = [&](std::size_t k) {
        const Point a = way.points[k], b = way.points[k + 1];
        const auto it = lanes.cells.find(grid_.flat(grid_.cell_at((a.x + b.x) / 2, (a.y + b.y) / 2)));
        return it == lanes.cells.end() ? -1 : it->second;
    };
    for (std::size_t k = index + 1; k-- > 0;)
        if (const int lane = held(k); lane >= 0) return lane;
    for (std::size_t k = index + 1; k + 1 < way.points.size(); ++k)
        if (const int lane = held(k); lane >= 0) return lane;
    return lanes.rest;
}

// The stretch before or after one's piece, over one end of that; nothing where the way does not cross it.
std::optional<std::size_t> Riding::across(const Way& way, std::size_t index, const Stretch& stretch, int end) {
    const std::size_t count = way.points.size() - 1;
    if ((end == 0) == stretch.forward()) {
        if (stretch.in < 0) {
            if (index == 0) return std::nullopt;
            const Stretch half = this->stretch(way, --index);
            if (half.piece != stretch.piece || half.in != end) return std::nullopt;
        }
        return index == 0 ? std::nullopt : std::optional(index - 1);
    }
    if (stretch.out < 0) {
        if (index + 1 >= count) return std::nullopt;
        const Stretch half = this->stretch(way, ++index);
        if (half.piece != stretch.piece || half.out != end) return std::nullopt;
    }
    return index + 1 >= count ? std::nullopt : std::optional(index + 1);
}

// How far to the right of its way a train rides on the track it meets a stretch's piece from, or goes on
// to, across one end of that piece; with `plain` only where the track there does not branch off other,
// nor is quadruple unless `wide`.
std::optional<double> Riding::met_side(const Way& way, std::size_t index, const Stretch& stretch, int end,
                                       const Lanings& lanes, bool plain, bool wide) {
    const auto beyond = across(way, index, stretch, end);
    if (!beyond) return std::nullopt;
    const Stretch other = this->stretch(way, *beyond);
    const int its = (end == 0) == stretch.forward() ? other.out : other.in;
    if (other.piece == nullptr || its < 0) return std::nullopt;
    if (plain && ((other.piece->piece.width == TrackWidth::QUADRUPLE && !wide) || other.piece->leaves >= 0)) return std::nullopt;
    const int track = track_of(*other.piece, other.forward(), lane_at(way, *beyond, lanes));
    return side(*other.piece, track, its, other.forward());
}

// Which of the tracks of a stretch's piece a train rides at the piece's first end and at its second: one
// all along but where it crosses over between those of quadruple track, and where the piece branches off
// other track the one that runs on from the track the train comes from or goes on to.
std::pair<int, int> Riding::tracks(const Way& way, std::size_t index, const Stretch& stretch, const Lanings& lanes) {
    const Lanes& piece = *stretch.piece;
    const bool forward = stretch.forward();
    const int lane = lane_at(way, index, lanes), mine = track_of(piece, forward, lane);
    if (piece.leaves >= 0) {
        const auto far = [&](std::size_t k) { return piece.leaves == 0 ? piece.paths[k].back() : piece.paths[k].front(); };
        const Spot3 own = far(static_cast<std::size_t>(mine));
        std::vector<int> forks = {mine};
        for (std::size_t k = static_cast<std::size_t>(piece.piece.width); k < piece.paths.size(); ++k)
            if (std::hypot(far(k).x - own.x, far(k).y - own.y) < 0.05) forks.push_back(static_cast<int>(k));
        if (forks.size() > 1) {
            const auto met = met_side(way, index, stretch, piece.leaves, lanes, false, false);
            if (!met) return {mine, mine};
            const auto off = [&](int fork) { return std::abs(side(piece, fork, piece.leaves, forward) - *met); };
            const int best = *std::min_element(forks.begin(), forks.end(), [&](int a, int b) { return off(a) < off(b); });
            return {best, best};
        }
    }
    if (piece.piece.width != TrackWidth::QUADRUPLE) return {mine, mine};
    std::array<int, 2> found{};
    for (const int end : {0, 1}) {
        const bool entering = (end == 0) == forward;
        const auto met = met_side(way, index, stretch, end, lanes, true, entering);
        int took = lane;
        if (met) {
            const auto off = [&](int each) { return std::abs(side(piece, track_of(piece, forward, each), end, forward) - *met); };
            if (off(1 - lane) < off(lane)) took = 1 - lane;
        }
        found[static_cast<std::size_t>(end)] = track_of(piece, forward, took);
    }
    return {found[0], found[1]};
}

// Adds the line a train rides along one stretch of a way.
void Riding::ride(const Way& way, std::size_t index, const Lanings& lanes, double shift, std::vector<Row>& rows) {
    const Stretch stretch = this->stretch(way, index);
    const double start = way.ends()[index] - shift, stop = way.ends()[index + 1] - shift;
    if (stretch.piece == nullptr) {
        const Point a = way.points[index], b = way.points[index + 1];
        rows.push_back({start, 0.0, {a.x * CELL_METRES, a.y * CELL_METRES}});
        rows.push_back({stop, 0.0, {b.x * CELL_METRES, b.y * CELL_METRES}});
        return;
    }
    const Lanes& piece = *stretch.piece;
    const auto [first, second] = tracks(way, index, stretch, lanes);
    const Path3& one = piece.paths[static_cast<std::size_t>(first)];
    const Path3& two = piece.paths[static_cast<std::size_t>(second)];
    const bool under = piece.piece.bed == TrackBed::TUNNEL;
    const Point middle = grid_.centre(stretch.cell);
    const std::vector<double> lengths = lengths_of(one), others = first != second ? lengths_of(two) : std::vector<double>{};
    const double whole = lengths.back() > 0 ? lengths.back() : 1.0;
    const auto place = [&](std::size_t i) {
        Place at{one[i].x, one[i].y, one[i].up, under};
        if (first != second) {
            const double t = lengths[i] / whole;
            const Point beside = part_way(two, others, t);
            at.x += (beside.x - at.x) * t;
            at.y += (beside.y - at.y) * t;
        }
        at.x += middle.x * CELL_METRES;
        at.y += middle.y * CELL_METRES;
        return at;
    };
    const auto step = [&](std::size_t end) {
        const Point way_on = grid_.track_steps()[static_cast<std::size_t>(piece.piece.ends[end])];
        return std::hypot(way_on.x, way_on.y);
    };
    const double half = step(0) / (step(0) + step(1));
    const bool whole_piece = stretch.in >= 0 && stretch.out >= 0, at_first = stretch.in == 0 || stretch.out == 0;
    const double from = whole_piece || at_first ? 0.0 : half, to = whole_piece || !at_first ? 1.0 : half;
    std::vector<Row> found;
    const auto add = [&](double share, const Place& at) {
        const double t = (share - from) / (to - from);
        found.push_back({start + (stretch.forward() ? t : 1 - t) * (stop - start), 0.0, at});
    };
    std::size_t k = 1;
    while (k + 1 < one.size() && lengths[k] / whole < half) ++k;
    const double before = lengths[k - 1] / whole, after = lengths[k] / whole;
    const Place mid = between(place(k - 1), place(k), after > before ? std::clamp((half - before) / (after - before), 0.0, 1.0) : 0.0);
    if (from > 0) add(half, mid);
    for (std::size_t i = from > 0 ? k : 0; i < (to < 1 ? k : one.size()); ++i) add(lengths[i] / whole, place(i));
    if (to < 1) add(half, mid);
    if (!stretch.forward()) std::reverse(found.begin(), found.end());
    rows.insert(rows.end(), found.begin(), found.end());
}

// The track of quadruple track a train takes in each cell it holds: where trains going one way keep to
// two tracks the one it holds, and through junctions and where quadruple track ends the one it held last
// before, or else the one it kept there or holds next. Of cells it let go of it keeps the one it rode.
Riding::Lanings Riding::lanes_of(const Train& train, const Blocks& blocks, Line& kept) const {
    if (!blocks.any_laned()) return {{}, train.lane};
    if (kept.held_for != train.path) kept.held.clear();
    std::vector<const Pass*> held;
    for (const Claim& claim : train.claims) held.push_back(&claim.pass);
    std::stable_sort(held.begin(), held.end(), [](const Pass* a, const Pass* b) { return a->start < b->start; });
    const auto before_or = [&](int cell, int lane) {
        const auto it = kept.held.find(cell);
        return it == kept.held.end() ? lane : it->second;
    };
    Lanings found;
    std::map<int, int> sure;
    std::optional<int> carried;
    std::vector<int> before;
    for (const Pass* pass : held) {
        if (blocks.laned(pass->cell)) {
            carried = pass->lane;
            for (const int each : before) found.cells[each] = before_or(each, pass->lane);
            before.clear();
            found.cells[pass->cell] = sure[pass->cell] = pass->lane;
        } else if (!carried) {
            before.push_back(pass->cell);
        } else {
            found.cells[pass->cell] = sure[pass->cell] = *carried;
        }
    }
    for (const int each : before) found.cells[each] = before_or(each, train.lane);
    for (const Pass* pass : held)
        if (pass->start <= train.along)
            if (const auto it = found.cells.find(pass->cell); it != found.cells.end()) sure.insert(*it);
    found.rest = carried.value_or(train.lane);
    for (const auto& [cell, lane] : kept.held)
        if (!found.cells.count(cell)) found.cells[cell] = sure[cell] = lane;
    const int start = grid_.flat(grid_.cell_at(train.path->points[0].x, train.path->points[0].y));
    if (!found.cells.count(start)) found.cells[start] = sure[start] = before_or(start, found.rest);
    kept.held = std::move(sure);
    kept.held_for = train.path;
    return found;
}

// Works a train's tracks out again if they may have changed, and says whether they have.
bool Riding::relane(const Train& train, const Blocks& blocks, Line& line) {
    holds_.clear();
    holds_.push_back({-1, train.lane, 0.0, false});
    for (const Claim& claim : train.claims)
        holds_.push_back({claim.pass.cell, claim.pass.lane, claim.pass.start, claim.pass.start <= train.along});
    if (line.settled && line.path == train.path && line.version == version_ && line.holds == holds_) return false;
    const std::map<int, int> held = line.held;
    Lanings lanes = lanes_of(train, blocks, line);
    line.settled = held == line.held;
    std::swap(line.holds, holds_);
    if (line.lanes == lanes) return false;
    line.lanes = std::move(lanes);
    return true;
}

void Riding::lay(const Train& train, Line& line) {
    struct Part {
        std::vector<Row> rows;
        bool turns = false;
    };
    const Way& way = *train.path;
    const std::size_t front = way.stretch(train.along);
    const std::size_t last = std::min(front + STRETCHES_AHEAD, way.points.size() - 2);
    std::vector<Part> parts;  // the furthest behind last
    double left = line.length * CELL_METRES + SPARE;
    for (std::size_t k = last + 1; k-- > 0 && (k >= front || left > 0);) {
        ride(way, k, line.lanes, 0.0, parts.emplace_back(Part{{}, turns(way, k)}).rows);
        if (k < front) left -= run(parts.back().rows);
    }
    line.to_start = left > 0;
    line.came = line.to_start ? came_by(train) : nullptr;
    if (line.came)
        for (std::size_t k = line.came->points.size() - 1; left > 0 && k-- > 0;) {
            ride(*line.came, k, line.lanes, line.came->length(), parts.emplace_back(Part{{}, turns(*line.came, k)}).rows);
            left -= run(parts.back().rows);
        }
    std::reverse(parts.begin(), parts.end());
    for (std::size_t i = 1; i < parts.size(); ++i)
        if (!parts[i].turns) join(parts[i - 1].rows, parts[i].rows);

    std::vector<Row>& rows = line.rows;
    rows.clear();
    line.legs = {{}};
    // Where a way starts or turns back its track runs on straight for what of a part is past there.
    if (left > 0) {
        const Row& start = parts.front().rows.front();
        rows.push_back({start.into - 1.0, -INTO_STOP, moved(start.at, way_of(parts.front().rows, 0, false), -INTO_STOP)});
        line.legs.back().from = 0.0;
    }
    double along = 0.0;
    for (std::size_t i = 0; i < parts.size(); ++i) {
        const std::vector<Row>& part = parts[i].rows;
        const bool turned = i > 0 && parts[i].turns;
        if (turned) {
            const Row end = rows.back();
            rows.push_back({end.into, along + INTO_STOP, moved(end.at, way_of(rows, line.legs.back().begin, true), INTO_STOP)});
            line.legs.back().end = rows.size();
            line.legs.push_back({rows.size(), 0, along});
            rows.push_back({end.into, along - INTO_STOP, moved(part.front().at, way_of(part, 0, false), -INTO_STOP)});
        }
        for (std::size_t k = 0; k < part.size(); ++k) {
            if (k > 0 || (i > 0 && !turned)) along += apart(rows.back().at, part[k].at);
            rows.push_back({part[k].into, along, part[k].at});
        }
    }
    line.legs.back().end = rows.size();
    line.from = front > 0 ? way.ends()[front] : -FAR;
    line.to = last + 2 >= way.points.size() ? FAR : way.ends()[last + 1];
}

void Riding::stand(const Train& train, const Blocks& blocks, const std::vector<std::pair<double, double>>& parts,
                   std::vector<Stand>& found) {
    found.clear();
    if (!train.path || train.path->points.size() < 2) return;
    keep_current();
    Line& line = kept_[&train];
    if (relane(train, blocks, line) || line.path != train.path || line.version != version_ || train.along < line.from ||
        train.along > line.to || line.length < train.length() || (line.to_start && line.came != came_by(train))) {
        line.path = train.path;
        line.version = version_;
        line.length = train.length();
        lay(train, line);
    }
    const std::vector<Row>& rows = line.rows;
    std::size_t k = 1;
    while (k + 1 < rows.size() && rows[k].into < train.along) ++k;
    const double gap = rows[k].into - rows[k - 1].into;
    const double share = gap > 0 ? std::clamp((train.along - rows[k - 1].into) / gap, 0.0, 1.0) : 1.0;
    const double front = rows[k - 1].along + (rows[k].along - rows[k - 1].along) * share;
    // Places are asked for from the front back, but for those of two parts side by side.
    std::size_t leg = line.legs.size() - 1;
    const auto at = [&](double along) {
        const Leg& on = line.legs[leg];
        k = std::clamp(k, on.begin + 1, on.end - 1);
        while (k > on.begin + 1 && rows[k - 1].along > along) --k;
        while (k + 1 < on.end && rows[k].along < along) ++k;
        const double long_ = rows[k].along - rows[k - 1].along;
        return between(rows[k - 1].at, rows[k].at, long_ > 0 ? std::clamp((along - rows[k - 1].along) / long_, 0.0, 1.0) : 1.0);
    };
    for (const auto& [behind, half] : parts) {
        const double middle = front - behind;
        while (leg > 0 && middle < line.legs[leg].from) --leg;
        Stand one{at(middle + BOGIES * half), at(middle - BOGIES * half)};
        one.out = middle >= line.legs[leg].from + std::max(half - BACK_IN_STOP, 0.0) - 1e-6;
        one.under = one.ahead.under && one.behind.under && at(middle + half).under && at(middle - half).under;
        found.push_back(one);
    }
}

std::optional<Riding::Edge> Riding::edge(Cell cell, int point) {
    keep_current();
    std::optional<Edge> found;
    if (!grid_.contains(cell)) return found;
    for (const Lanes& piece : laid(cell)) {
        if (!piece.piece.ends_at(point)) continue;
        const int end = piece.piece.ends[0] == point ? 0 : 1;
        for (int track = 0; track < static_cast<int>(piece.piece.width); ++track) {
            // Of the way in, over this end.
            const double right = side(piece, track, end, end == 0);
            const Path3& path = piece.paths[static_cast<std::size_t>(track)];
            const double up = end == 0 ? path.front().up : path.back().up;
            const bool under = piece.piece.bed == TrackBed::TUNNEL;
            if (!found || right > found->right) found = Edge{right, found ? std::max(up, found->up) : up, under};
        }
    }
    return found;
}

}  // namespace rail
