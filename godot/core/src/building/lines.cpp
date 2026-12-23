#include "lines.hpp"

#include <algorithm>
#include <cmath>
#include <set>

namespace rail {

namespace {

// How far apart two tracks beside each other lie, and the outer ones of four from the middle, in cells.
constexpr double APART = 0.0684;
constexpr double INNER = APART / 2;
constexpr double OUTER = 1.5 * APART;
// How far apart the tracks either side of a station's island lie, and how far into the station's cell
// they have opened out to that.
constexpr double ISLAND = 0.083;
constexpr double ISLAND_FROM = 0.22;
// How far from the middle of its cell a bend begins, how much of the way to the edge it takes at most,
// and how round it is at least.
constexpr double BEND = 0.5;
constexpr double REACH = 0.98;
constexpr double BEND_RADIUS = 0.25;
constexpr double TURNOUT_RADIUS = 0.6;
// How far along a track crosses over to the one beside it for each cell it crosses.
constexpr double CROSSOVER = 4.0;
constexpr double STEP = 1.0 / 24;
constexpr int ARC_STEPS = 16;
// How far from every edge of its cell track that nothing joins stops, with the ground strewn on either side of it, and
// how far that reaches from its rails' middle, in metres.
constexpr double OPEN_SHORT = 9.0;
constexpr double STREWN = 3.2;
// How high a bridge carries its track over a river and a flyover over other track, in metres; how far
// inside its cell a bridge's ramp begins to fall and how far it runs out into the next one.
constexpr double BRIDGE_HIGH = 10.0;
constexpr double FLYOVER_HIGH = 15.0;
constexpr double GUIDEWAY_HIGH = 13.4;  // over the ground, or the bridge it goes along
constexpr double RAMP_IN = 16.7;
constexpr double RAMP_OUT = 55.3;
// How long the span of a flyover is at least, from pier to pier, in metres.
constexpr double SPAN = CELL_METRES - 2 * RAMP_IN;
// How far a pier where a bridge begins to fall reaches along it and across it from its middle, under one track, two and
// four, and how far from the middle of a track nothing may stand, in metres.
constexpr double PIER_ALONG = 2.0;
constexpr double PIER_ACROSS[] = {0.0, 4.4, 7.0, 0.0, 12.0};
constexpr double CLEAR = 2.2;
constexpr double TRACKS_APART = 5.0;

using Path = std::vector<Point>;

Point operator+(Point a, Point b) { return {a.x + b.x, a.y + b.y}; }
Point operator-(Point a, Point b) { return {a.x - b.x, a.y - b.y}; }
Point operator*(Point a, double by) { return {a.x * by, a.y * by}; }
double dot(Point a, Point b) { return a.x * b.x + a.y * b.y; }
double cross(Point a, Point b) { return a.x * b.y - a.y * b.x; }
double length(Point a) { return std::hypot(a.x, a.y); }

double eased(double share) {
    share = std::clamp(share, 0.0, 1.0);
    return share * share * (3 - 2 * share);
}

std::vector<double> lengths_of(const Path& path) {
    std::vector<double> found = {0.0};
    for (std::size_t i = 1; i < path.size(); ++i) found.push_back(found.back() + length(path[i] - path[i - 1]));
    return found;
}

// The path moved `sides` to its left on the ground, by one amount for each point, joined at each bend
// where the moved lines meet.
Path moved(const Path& path, const std::vector<double>& sides) {
    std::vector<Point> normals;
    for (std::size_t i = 1; i < path.size(); ++i) {
        const Point way = path[i] - path[i - 1];
        const double long_ = length(way) > 0 ? length(way) : 1.0;
        normals.push_back({-way.y / long_, way.x / long_});
    }
    Path found;
    for (std::size_t i = 0; i < path.size(); ++i) {
        const Point before = normals[i == 0 ? 0 : i - 1], after = normals[std::min(i, normals.size() - 1)];
        const Point both = before + after;
        const double met = std::max(0.5, dot(both, before));
        found.push_back(path[i] + both * (sides[i] / met));
    }
    return found;
}

Path dense(const Path& path) {
    Path found = {path.front()};
    for (std::size_t i = 1; i < path.size(); ++i) {
        const Point way = path[i] - path[i - 1];
        const int parts = std::max(1, static_cast<int>(std::ceil(length(way) / STEP)));
        for (int k = 1; k <= parts; ++k) found.push_back(path[i - 1] + way * (static_cast<double>(k) / parts));
    }
    return found;
}

// The line from `start` through `middle` to `end`, rounded off round the middle on a circle.
Path bend(Point start, Point middle, Point end, double radius) {
    const Point a = start - middle, b = end - middle;
    const double la = length(a), lb = length(b);
    const Point ua = a * (1 / la), ub = b * (1 / lb);
    const double cosine = dot(ua, ub);
    if (cosine < -0.999999) return {start, middle, end};
    const double half = std::acos(std::clamp(cosine, -1.0, 1.0)) / 2;
    const double tangent = std::min(std::max(BEND, radius / std::tan(half)), REACH * std::min(la, lb));
    const Point across = (ua + ub) * (1 / length(ua + ub));
    const Point hub = across * (tangent / std::cos(half));
    const Point p = ua * tangent - hub, q = ub * tangent - hub;
    const double first = std::atan2(p.y, p.x), full = 2 * M_PI;
    double sweep = std::fmod(std::atan2(q.y, q.x) - first + M_PI, full);
    if (sweep < 0) sweep += full;
    sweep -= M_PI;
    const double round_by = tangent * std::tan(half);
    Path found = {start};
    for (int k = 0; k <= ARC_STEPS; ++k) {
        const double angle = first + sweep * k / ARC_STEPS;
        found.push_back(middle + hub + Point{std::cos(angle), std::sin(angle)} * round_by);
    }
    found.push_back(end);
    return found;
}

// How far on from `a` along `along`, and back from `b` against `onward`, the lines through them meet.
std::optional<std::pair<double, double>> corner(Point a, Point along, Point b, Point onward) {
    const double det = along.y * onward.x - along.x * onward.y;
    if (std::abs(det) < 1e-9) return std::nullopt;
    const Point gap = b - a;
    return std::pair{(gap.y * onward.x - gap.x * onward.y) / det, (along.y * gap.x - along.x * gap.y) / det};
}

// A track turning out of the one the line begins on: in `start` to the line's left and out `end` to its
// left, straight on and then round in one curve. Nothing where it would have to swing back.
std::optional<Path> turnout(const Path& line, double start, double end) {
    const Point in = line[1] - line[0], out = line[line.size() - 1] - line[line.size() - 2];
    const Point a = moved({line[0], line[1]}, {start, start}).front();
    const Point b = moved({line[line.size() - 2], line.back()}, {end, end}).back();
    const auto met = corner(a, in, b, out);
    if (!met || met->first <= 0 || met->second <= 0) return std::nullopt;
    return bend(a, a + in * met->first, b, TURNOUT_RADIUS);
}

// Another track of the same line, `main` to its left, running over in an easy S to the one `turning`
// turns out of and on along that.
Path crossover(const Path& line, double main, const Path& turning) {
    const Point way = (line[1] - line[0]) * (1 / length(line[1] - line[0])), side = {-way.y, way.x};
    const Point a = line[0] + side * main;
    const double turn = dot(turning[1] - turning[0], way), across = dot(turning[0] - a, side);
    const double span = std::min(turn, std::abs(across) * CROSSOVER);
    constexpr int STEPS = 12;
    Path found = {a};
    for (int k = 0; k <= STEPS; ++k) {
        const double share = static_cast<double>(k) / STEPS;
        found.push_back(a + way * (turn - span * (1 - share)) + side * (across * eased(share)));
    }
    found.insert(found.end(), turning.begin() + 2, turning.end());
    return found;
}

// How far to the left each of `lanes` tracks lies where the line is `tracks` wide.
std::vector<double> lane_sides(int tracks, int lanes) {
    if (lanes == 1) return {0.0};
    if (lanes == 2) {
        const double out = tracks >= 4 ? OUTER : tracks == 2 ? INNER : 0.0;
        return {-out, out};
    }
    if (tracks >= 4) return {-OUTER, -INNER, INNER, OUTER};
    if (tracks >= 2) return {-INNER, -INNER, INNER, INNER};
    return {0.0, 0.0, 0.0, 0.0};
}

// How far up a ramp stands `share` of the way along it, bent at its foot and its head.
double ramp(double share) {
    constexpr double ROUNDED = 1.0 / 6, STEEP = 1.0 / (1.0 - ROUNDED);
    const double u = std::clamp(share, 0.0, 1.0);
    if (u < ROUNDED) return STEEP * u * u / (2 * ROUNDED);
    if (u > 1 - ROUNDED) return 1 - STEEP * (1 - u) * (1 - u) / (2 * ROUNDED);
    return STEEP * (u - ROUNDED / 2);
}

// The part of a path between two places along it.
template <class Spot, class Between, class Long>
std::vector<Spot> cut(const std::vector<Spot>& path, double from, double to, Between between, Long apart) {
    std::vector<Spot> found;
    double along = 0.0;
    for (std::size_t i = 1; i < path.size(); ++i) {
        const double step = apart(path[i - 1], path[i]);
        const double next = along + step;
        if (next >= from && along <= to && step > 0) {
            if (found.empty()) found.push_back(between(path[i - 1], path[i], std::max(0.0, (from - along) / step)));
            found.push_back(between(path[i - 1], path[i], std::min(1.0, (to - along) / step)));
        }
        along = next;
    }
    return found;
}

}  // namespace

Point Lines::half_step(int point) const { return grid_.track_steps()[static_cast<std::size_t>(point)] * 0.5; }

std::vector<Track> Lines::tracks_at(Cell cell) const {
    std::vector<Track> found;
    for (const Track& piece : built_.track_at(cell)) {
        if (guideways_ && piece.maglev) found.push_back(guideway_of(piece));
        if (!guideways_ && piece.rails) found.push_back(piece);
    }
    return found;
}

std::vector<Track> Lines::joined(Cell cell, int point) const {
    const Exit beyond = grid_.track_exit(cell, point);
    std::vector<Track> found;
    if (!grid_.contains(beyond.cell)) return found;
    for (const Track& piece : tracks_at(beyond.cell))
        if (piece.ends_at(beyond.point)) found.push_back(piece);
    return found;
}

// The track drawn through a station or an engine shed: as wide as the widest coming in.
Track Lines::through(Cell stop) const {
    Track found{.cell = stop, .ends = built_.station_ends(stop)};
    if (found.ends[0] > found.ends[1]) std::swap(found.ends[0], found.ends[1]);
    for (const int point : found.ends)
        for (const Track& piece : joined(stop, point)) {
            found.width = std::max(found.width, piece.width);
            found.electric = found.electric || piece.electric;
        }
    return found;
}

// Whether any track at all comes into a stop, on rails or a guideway.
bool Lines::comes_in(Cell stop) const {
    return std::ranges::any_of(built_.station_ends(stop), [&](int point) {
        const Exit beyond = grid_.track_exit(stop, point);
        return grid_.contains(beyond.cell) &&
               std::ranges::any_of(built_.track_at(beyond.cell), [&](const Track& piece) { return piece.ends_at(beyond.point); });
    });
}

Lines::Meets Lines::meets(const Track& piece, int point) const {
    const Exit beyond = grid_.track_exit(piece.cell, point);
    if (!grid_.contains(beyond.cell)) return Meets::NOTHING;
    if (built_.is_stop(beyond.cell)) {
        const Ends ends = built_.station_ends(beyond.cell);
        return ends[0] == beyond.point || ends[1] == beyond.point ? Meets::STOP : Meets::NOTHING;
    }
    Meets found = Meets::NOTHING;
    for (const Track& other : joined(piece.cell, point)) {
        if (other.bed == TrackBed::BRIDGE) return Meets::BRIDGE;
        found = other.bed == TrackBed::TUNNEL ? Meets::STOP : Meets::TRACK;
    }
    return found;
}

bool Lines::is_open(const Track& piece, int point) const {
    return piece.bed != TrackBed::TUNNEL && meets(piece, point) == Meets::NOTHING;
}

// How far before it would leave its cell by a point track stops that nothing joins there, in metres: by a corner it would
// run on between the cells on either side.
double Lines::short_by(const Track& piece, int point) const {
    const Point leaves = grid_.track_steps()[static_cast<std::size_t>(point)] * 0.5;
    const double whole = length(leaves);
    const double wide = (static_cast<int>(piece.width) - 1) * APART / 2 + STREWN / CELL_METRES;
    double reach = whole;
    for (const Point& out : grid_.edge_normals())
        if (const double ahead = dot(leaves, out) / whole; ahead > 1e-6)
            reach = std::min(reach, (0.5 - OPEN_SHORT / CELL_METRES - std::abs(cross(leaves, out)) / whole * wide) / ahead);
    return (whole - reach) * CELL_METRES;
}

bool Lines::wired_on(const Track& piece, int point) const {
    for (const Track& other : tracks_at(piece.cell))
        if (other.electric && !(other == piece) && other.ends_at(point)) return true;
    const Exit beyond = grid_.track_exit(piece.cell, point);
    if (grid_.contains(beyond.cell) && built_.is_stop(beyond.cell)) return meets(piece, point) == Meets::STOP && through(beyond.cell).electric;
    return std::ranges::any_of(joined(piece.cell, point), &Track::electric);
}

int Lines::width_beyond(const Track& piece, int point) const {
    const Exit beyond = grid_.track_exit(piece.cell, point);
    const int own = static_cast<int>(piece.width);
    if (!grid_.contains(beyond.cell)) return own;
    if (built_.is_stop(beyond.cell)) return static_cast<int>(through(beyond.cell).width);
    int widest = 0;
    for (const Track& other : joined(piece.cell, point)) widest = std::max(widest, static_cast<int>(other.width));
    return widest == 0 ? own : widest;
}

std::array<Lines::Sides, 2> Lines::ends_of(const Track& piece) {
    std::array<Sides, 2> found;
    const int lanes = static_cast<int>(piece.width);
    for (std::size_t end = 0; end < 2; ++end) {
        const int point = piece.ends[end];
        if (const auto& leaves = branch(piece, point)) {
            for (const Sides& joins : leaves->joins) found[end].push_back(joins.front());
        } else {
            found[end] = lane_sides(std::min(lanes, width_beyond(piece, point)), lanes);
            const double shift = aside(piece, point);
            for (double& side : found[end]) side += shift;
        }
    }
    return found;
}

// How far to the left of the middle a piece goes on at an end where wider track turns off from it: from the
// tracks on its own side, as between two tracks its rails would meet none.
double Lines::aside(const Track& piece, int point) const {
    if (built_.is_stop(piece.cell)) return 0.0;
    std::optional<Track> wider;
    for (const Track& other : tracks_at(piece.cell)) {
        if (!other.ends_at(point) || other.width <= piece.width) continue;
        if (!wider || grid_.track_turn(other.ends[0], other.ends[1]) < grid_.track_turn(wider->ends[0], wider->ends[1])) wider = other;
    }
    if (!wider) return 0.0;
    const int lanes = static_cast<int>(piece.width), there = std::min(static_cast<int>(wider->width), width_beyond(piece, point));
    if (there <= lanes) return 0.0;
    const double side = cross(half_step(wider->other_end(point)), half_step(piece.other_end(point))) > 0 ? 1.0 : -1.0;
    const double out = lane_sides(there, there).back() - lane_sides(lanes, lanes).back();
    return (point == piece.ends[0] ? side : -side) * out;
}

const std::optional<Lines::Branch>& Lines::branch(const Track& piece, int point) {
    const Key key = {piece.cell, piece.ends, point};
    const auto kept = branches_.find(key);
    if (kept != branches_.end()) return kept->second;
    std::optional<Branch> found = find_branch(piece, point);
    return branches_.emplace(key, std::move(found)).first->second;
}

// Where a piece's tracks leave from at an end it shares with straighter track in its cell at least as
// wide: each joins every track there going its way and leaves from the one furthest to the side it
// turns to that it can turn out of in one curve.
std::optional<Lines::Branch> Lines::find_branch(const Track& piece, int point) {
    const double turn = grid_.track_turn(piece.ends[0], piece.ends[1]);
    std::optional<Track> main;
    double straightest = turn - 1e-6;
    if (!built_.is_stop(piece.cell))
        for (const Track& other : tracks_at(piece.cell)) {
            if (other == piece || !other.ends_at(point) || other.width < piece.width) continue;
            const double its = grid_.track_turn(other.ends[0], other.ends[1]);
            if (its < straightest) {
                straightest = its;
                main = other;
            }
        }
    if (!main) return std::nullopt;
    const double from_here = point == main->ends[0] ? 1.0 : -1.0;
    Sides tracks = ends_of(*main)[point == main->ends[0] ? 0 : 1];
    for (double& lane : tracks) lane *= from_here;
    std::sort(tracks.begin(), tracks.end());
    tracks.erase(std::unique(tracks.begin(), tracks.end(), [](double a, double b) { return std::abs(a - b) < 1e-9; }),
                 tracks.end());
    const Sides own = lane_sides(static_cast<int>(piece.width), static_cast<int>(piece.width));
    const double side = cross(half_step(main->other_end(point)), half_step(piece.other_end(point))) > 0 ? 1.0 : -1.0;
    Branch found;
    for (std::size_t i = 0; i < own.size(); ++i) {
        Sides joins;
        if (own.size() == tracks.size()) {
            joins = {tracks[i]};
        } else {
            for (const double lane : tracks)
                if (own.size() == 1 || lane * own[i] > 0) joins.push_back(lane);
            if (joins.empty()) joins = tracks;
            std::stable_sort(joins.begin(), joins.end(), [side](double a, double b) { return a * side > b * side; });
        }
        std::stable_partition(joins.begin(), joins.end(),
                              [&](double lane) { return turns_out(piece, point, *main, lane, own[i]); });
        found.joins.push_back(std::move(joins));
    }
    if (point != piece.ends[0]) {
        std::reverse(found.joins.begin(), found.joins.end());
        for (Sides& joins : found.joins)
            for (double& lane : joins) lane = -lane;
    }
    return found;
}

bool Lines::turns_out(const Track& piece, int point, const Track& main, double lane, double mine) const {
    const Point here = half_step(point), along = half_step(main.other_end(point)) - here;
    const Point there = half_step(piece.other_end(point));
    const Point start = moved({here, here + along}, {lane, lane}).front();
    const Point end = moved({Point{}, there}, {mine, mine}).back();
    const auto met = corner(start, along, end, there);
    return met && met->first > 0 && met->second > 0;
}

Lines::Path Lines::centre_line(const Track& piece) {
    return dense(bend(half_step(piece.ends[0]), {}, half_step(piece.ends[1]), BEND_RADIUS));
}

std::vector<Lines::Path> Lines::branched(const Track& piece, const Path& along) {
    auto [at_start, at_end] = ends_of(piece);
    Path line = along;
    const auto* leaves = &branch(piece, piece.ends[0]);
    const bool backwards = !*leaves;
    if (backwards) {
        leaves = &branch(piece, piece.ends[1]);
        std::swap(at_start, at_end);
        std::reverse(line.begin(), line.end());
    }
    const double way = backwards ? -1.0 : 1.0;
    const std::vector<double> lengths = lengths_of(line);
    std::vector<Path> turning, found;
    for (std::size_t i = 0; i < at_start.size(); ++i) {
        const double start = at_start[i] * way, end = at_end[i] * way;
        std::optional<Path> path = turnout(line, start, end);
        if (!path) {
            Sides sides;
            for (const double run : lengths) sides.push_back(start + (end - start) * eased(run / lengths.back()));
            path = moved(line, sides);
        }
        turning.push_back(std::move(*path));
    }
    found = turning;
    for (std::size_t k = 0; k < (*leaves)->joins.size(); ++k) {
        const Sides& joins = (*leaves)->joins[k];
        for (std::size_t other = 1; other < joins.size(); ++other) {
            std::optional<Path> path = turnout(line, joins[other] * way, at_end[k] * way);
            found.push_back(path ? std::move(*path) : crossover(line, joins[other] * way, turning[k]));
        }
    }
    for (Path& path : found) {
        path = dense(path);
        if (backwards) std::reverse(path.begin(), path.end());
    }
    return found;
}

std::vector<Lines::Path> Lines::lanes_of(const Track& piece, const Path& line) {
    if (branch(piece, piece.ends[0]) || branch(piece, piece.ends[1])) return branched(piece, line);
    const int width = static_cast<int>(piece.width);
    Sides full = lane_sides(width, width);
    double opening = 2.0;
    if (width == 4 && built_.is_stop(piece.cell)) {
        full = {-INNER - ISLAND, -INNER, INNER, INNER + ISLAND};
        opening = 1 / ISLAND_FROM;
    }
    std::array<Sides, 2> ends = ends_of(piece);
    for (std::size_t end = 0; end < 2; ++end)
        if (is_open(piece, piece.ends[end])) ends[end] = full;
    const std::vector<double> lengths = lengths_of(line);
    std::vector<Path> found;
    for (std::size_t lane = 0; lane < full.size(); ++lane) {
        Sides sides;
        for (const double run : lengths) {
            const double share = run / lengths.back();
            const double from = ends[share < 0.5 ? 0 : 1][lane];
            sides.push_back(from + (full[lane] - from) * eased(opening * std::min(share, 1 - share)));
        }
        found.push_back(moved(line, sides));
    }
    return found;
}

std::vector<Track> Lines::bridge_of(const Track& piece) const {
    std::vector<Track> found = {piece};
    for (std::size_t i = 0; i < found.size(); ++i) {
        const Cell cell = found[i].cell;
        const Ends ends = found[i].ends;
        for (const int point : ends)
            for (const Track& next : joined(cell, point))
                if (next.bed == TrackBed::BRIDGE && std::ranges::none_of(found, [&](const Track& one) { return one.cell == next.cell && one.ends == next.ends; }))
                    found.push_back(next);
    }
    return found;
}

double Lines::height_of(const Track& piece) {
    const auto [known, made] = heights_.try_emplace({piece.cell, piece.ends}, BRIDGE_HIGH);
    if (made) {
        const std::vector<Track> all = bridge_of(piece);
        const bool over_track = std::ranges::any_of(all, [this](const Track& one) { return built_.is_flyover(one); });
        for (const Track& one : all) heights_[{one.cell, one.ends}] = over_track ? FLYOVER_HIGH : BRIDGE_HIGH;
    }
    return known->second;
}

// How high a piece runs `along` metres from its first end.
double Lines::ramp_out(const Track& piece, int point) {
    if (!built_.is_flyover(piece)) return RAMP_OUT;
    return lengths_of(centre_line(joined(piece.cell, point).front())).back() * CELL_METRES;
}

double Lines::ramp_in(const Track& piece, int point) {
    if (!built_.is_flyover(piece)) return RAMP_IN;
    const auto [known, made] = ramps_in_.try_emplace({piece.cell, point}, 0.0);
    double& in = known->second;
    if (!made) return in;
    Path line = centre_line(piece);
    in = (lengths_of(line).back() * CELL_METRES - SPAN) / 2;
    if (point == piece.ends[1]) std::reverse(line.begin(), line.end());
    const auto between = [](Point a, Point b, double t) { return a + (b - a) * t; };
    const auto apart = [](Point a, Point b) { return length(b - a) * CELL_METRES; };
    const double across = PIER_ACROSS[static_cast<std::size_t>(piece.width)];
    const auto stands_clear = [&] {
        const Path reached = cut(line, 0.0, in, between, apart);
        const Point foot = reached.back(), back = foot - reached[reached.size() - 2], way = back * (1 / length(back));
        return std::ranges::none_of(built_.track_at(piece.cell), [&](const Track& below) {
            if (below.bed == TrackBed::BRIDGE) return false;
            const double room = CLEAR + TRACKS_APART / 2 * (static_cast<int>(below.width) - 1);
            return std::ranges::any_of(centre_line(below), [&](Point spot) {
                const Point off = (spot - foot) * CELL_METRES;
                return std::hypot(std::max(std::abs(dot(off, way)) - PIER_ALONG, 0.0), std::max(std::abs(cross(way, off)) - across, 0.0)) < room;
            });
        });
    };
    while (in > 1.0 && !stands_clear()) in -= 1.0;
    return in;
}

double Lines::rise(const Track& piece, double along, double length) {
    const std::array<double, 2> from = {along, length - along};
    if (piece.bed == TrackBed::BRIDGE) {
        const std::array<Meets, 2> met = {meets(piece, piece.ends[0]), meets(piece, piece.ends[1])};
        // Between two stations a bridge lies level with them.
        if (met[0] == Meets::STOP && met[1] == Meets::STOP) return 0.0;
        double share = 1.0;
        for (std::size_t end = 0; end < 2; ++end) {
            if (met[end] == Meets::STOP) share = std::min(share, ramp(from[end] / (length / 2 + RAMP_IN)));
            if (met[end] == Meets::TRACK) {
                const double out = ramp_out(piece, piece.ends[end]);
                share = std::min(share, ramp((out + from[end]) / (out + ramp_in(piece, piece.ends[end]))));
            }
        }
        return height_of(piece) * share;
    }
    double up = 0.0;
    if (piece.bed != TrackBed::GROUND || built_.is_stop(piece.cell)) return up;
    for (std::size_t end = 0; end < 2; ++end)
        for (const Track& other : joined(piece.cell, piece.ends[end])) {
            if (other.bed != TrackBed::BRIDGE) continue;
            const int point = grid_.track_exit(piece.cell, piece.ends[end]).point;
            const double out = ramp_out(other, point), runs = built_.is_flyover(other) ? length : RAMP_OUT;
            up = std::max(up, height_of(other) * ramp(out * (1 - from[end] / runs) / (out + ramp_in(other, point))));
        }
    return up;
}

std::vector<Lanes> Lines::at(Cell cell) {
    std::vector<Track> pieces = tracks_at(cell);
    if (built_.is_stop(cell)) {
        // Rails lie in a stop no track comes into yet, but not in one only guideways come into.
        const Track own = through(cell);
        const bool runs_on = std::ranges::any_of(own.ends, [&](int point) { return !joined(cell, point).empty(); });
        pieces.clear();
        if (runs_on || (!guideways_ && !comes_in(cell))) pieces.push_back(own);
    }
    std::vector<Lanes> found;
    for (const Track& piece : pieces) {
        Lanes lanes{.piece = piece};
        const Path line = centre_line(piece);
        const std::vector<Path> paths = lanes_of(piece, line);
        for (std::size_t end = 0; end < 2; ++end) lanes.open[end] = is_open(piece, piece.ends[end]);
        for (const int end : {1, 0})
            if (branch(piece, piece.ends[static_cast<std::size_t>(end)])) lanes.leaves = end;
        const auto between = [](Spot3 a, Spot3 b, double t) {
            return Spot3{a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.up + (b.up - a.up) * t};
        };
        const auto apart = [](Spot3 a, Spot3 b) { return std::hypot(b.x - a.x, b.y - a.y); };
        for (const Path& path : paths) {
            const std::vector<double> lengths = lengths_of(path);
            const double whole = lengths.back() * CELL_METRES;
            Path3 spots;
            for (std::size_t i = 0; i < path.size(); ++i) {
                const double up = rise(piece, lengths[i] * CELL_METRES, whole);
                lanes.lifted = lanes.lifted || up > 0;
                spots.push_back({path[i].x * CELL_METRES, path[i].y * CELL_METRES, up + (guideways_ ? GUIDEWAY_HIGH : 0.0)});
            }
            if (lanes.open[0] || lanes.open[1])
                spots = cut(spots, lanes.open[0] ? short_by(piece, piece.ends[0]) : 0.0,
                            whole - (lanes.open[1] ? short_by(piece, piece.ends[1]) : 0.0), between, apart);
            lanes.paths.push_back(std::move(spots));
        }
        found.push_back(std::move(lanes));
    }
    return found;
}

Path3 Lines::middle(const Track& piece) {
    const Path line = centre_line(piece);
    const std::vector<double> lengths = lengths_of(line);
    const Point at = grid_.centre(piece.cell);
    Path3 found;
    for (std::size_t i = 0; i < line.size(); ++i)
        found.push_back({(at.x + line[i].x) * CELL_METRES, (at.y + line[i].y) * CELL_METRES,
                         rise(piece, lengths[i] * CELL_METRES, lengths.back() * CELL_METRES)});
    return found;
}

std::vector<Span> Lines::spans() {
    std::set<std::pair<Cell, Ends>> seen;
    std::vector<Span> found;
    const auto placed = [this](const Track& piece, bool forward) {
        Path line = centre_line(piece);
        const Point middle = grid_.centre(piece.cell);
        for (Point& one : line) one = (one + middle) * CELL_METRES;
        if (!forward) std::reverse(line.begin(), line.end());
        return line;
    };
    const auto onto = [](Path& line, const Path& more) {
        line.insert(line.end(), more.begin() + (line.empty() ? 0 : 1), more.end());
    };
    for (const Track& first : built_.track()) {
        if (first.bed != TrackBed::BRIDGE || seen.contains({first.cell, first.ends})) continue;
        // Back to where the bridge begins, then along it.
        std::vector<std::pair<Track, bool>> run = {{first, true}};
        seen.insert({first.cell, first.ends});
        for (const bool ahead : {false, true}) {
            for (;;) {
                const auto& [piece, forward] = ahead ? run.back() : run.front();
                const int point = piece.ends[ahead == forward ? 1 : 0];
                const int entry = grid_.track_exit(piece.cell, point).point;
                const std::vector<Track> others = joined(piece.cell, point);
                const auto next = std::find_if(others.begin(), others.end(), [&](const Track& other) {
                    return other.bed == TrackBed::BRIDGE && !seen.contains({other.cell, other.ends});
                });
                if (next == others.end()) break;
                seen.insert({next->cell, next->ends});
                const bool in_first = next->ends[0] == entry;
                run.insert(ahead ? run.end() : run.begin(), {*next, ahead == in_first});
            }
        }
        Span span{.piece = first, .high = height_of(first)};
        span.flyover = std::ranges::any_of(run, [this](const auto& one) { return built_.is_flyover(one.first); });
        const auto& [head, head_forward] = run.front();
        const auto& [tail, tail_forward] = run.back();
        const int in = head.ends[head_forward ? 0 : 1], out = tail.ends[tail_forward ? 1 : 0];
        const Meets met_in = meets(head, in), met_out = meets(tail, out);
        const auto between = [](Point a, Point b, double t) { return a + (b - a) * t; };
        const auto apart = [](Point a, Point b) { return length(b - a); };
        const auto ramp_of = [&](const Track& piece, int point, bool before) {
            const Track beside = joined(piece.cell, point).front();
            const int entry = grid_.track_exit(piece.cell, point).point;
            const Path line = placed(beside, (beside.ends[0] == entry) != before);
            const double whole = lengths_of(line).back(), runs = ramp_out(piece, point);
            return before ? cut(line, whole - runs, whole, between, apart) : cut(line, 0.0, runs, between, apart);
        };
        if (met_in == Meets::TRACK) {
            onto(span.line, ramp_of(head, in, true));
            span.level = lengths_of(span.line).back() + ramp_in(head, in);
        }
        double level_part = 0.0;
        for (const auto& [piece, forward] : run) {
            span.cells.push_back(piece.cell);
            const Path line = placed(piece, forward);
            level_part += lengths_of(line).back();
            onto(span.line, line);
        }
        const double whole = lengths_of(span.line).back();
        span.level_to = whole - (met_out == Meets::TRACK ? ramp_in(tail, out) : 0.0);
        span.foot_to = whole;
        if (met_out == Meets::TRACK) {
            onto(span.line, ramp_of(tail, out, false));
            span.foot_to = lengths_of(span.line).back();
        }
        const double alone = level_part / static_cast<double>(run.size()) / 2 + RAMP_IN;
        if (met_in == Meets::STOP && met_out == Meets::STOP) {
            span.high = 0.0;
        } else if (met_in == Meets::STOP) {
            span.level = std::min(alone, span.level_to);
        } else if (met_out == Meets::STOP) {
            span.level_to = std::max(span.foot_to - alone, span.level);
        }
        found.push_back(std::move(span));
    }
    return found;
}

}  // namespace rail
