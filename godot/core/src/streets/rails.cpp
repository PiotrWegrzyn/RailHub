#include "rails.hpp"

#include <algorithm>
#include <numbers>

#include "../tables.hpp"
#include "print.hpp"

namespace rail::streets {

namespace {

struct Rules {
    Rules() {
        const auto read = [](const char* module, const char* name) { return table("streets", module)[name].real(); };
        half_bank = read("track_art", "BANK") / 2;
        inner = read("track_art", "DOUBLE_SPACING") / 2;
        outer = read("track_art", "QUADRUPLE_OUTER");
        island = read("track_art", "ISLAND_TRACKS");
        straight = read("scenery", "BED_STRAIGHT");
        strays = read("scenery", "FENCE_STRAYS");
        fence_out = (0.5 - read("fences", "FENCE_INSET")) / std::cos(std::numbers::pi / 6);
        metres = read("lit_scene", "CELL_METRES");
        for (const Value& one : table("streets", "stations")["REACHES"].list())
            reaches.emplace_back(one[0].real(), one[1].real());
    }

    // How far the outermost of so many tracks lies from their middle, in a station beyond the islands between them.
    double spread(TrackWidth width, bool station = false) const {
        if (width == TrackWidth::QUADRUPLE) return station ? inner + island : outer;
        return width == TrackWidth::DOUBLE ? inner : 0.0;
    }

    double half_bank;  // the bed of one track, in cells as all but the last two
    double inner, outer, island;  // the outer of two tracks and of four from their middle, and what an island takes
    double straight;   // how far either way of where it leaves a cell track runs straight
    double strays;     // how near a bed the end of a fence counts as on it
    double fence_out;  // from a cell's middle to where the fences along two of its sides meet
    double metres;     // to a cell
    // How far either way along its track and how far back the house of a station reaches at each level, in metres.
    std::vector<std::pair<double, double>> reaches;
};

const Rules& rules() {
    static const Rules found;
    return found;
}

double radians(double degrees) { return degrees * std::numbers::pi / 180; }

// Where the fences along the side before corner k of a cell and the one after it meet.
Point fence_end(Point middle, int corner) {
    const double turn = radians(60.0 * corner) - std::numbers::pi / 6;
    return {middle.x + rules().fence_out * std::cos(turn), middle.y + rules().fence_out * std::sin(turn)};
}

// How near a stretch from a to b comes to one from c to d.
double apart(Point a, Point b, Point c, Point d) {
    const auto across = [](Point from, Point to, Point at) { return (to.x - from.x) * (at.y - from.y) - (to.y - from.y) * (at.x - from.x); };
    if (across(a, b, c) * across(a, b, d) < 0 && across(c, d, a) * across(c, d, b) < 0) return 0.0;
    const auto away = [](Point at, Point from, Point to) {
        const Point way = {to.x - from.x, to.y - from.y};
        const double long_ = way.x * way.x + way.y * way.y;
        const double share = long_ == 0.0 ? 0.0 : std::clamp(((at.x - from.x) * way.x + (at.y - from.y) * way.y) / long_, 0.0, 1.0);
        return std::hypot(at.x - from.x - way.x * share, at.y - from.y - way.y * share);
    };
    return std::min({away(a, c, d), away(b, c, d), away(c, a, b), away(d, a, b)});
}

// The track that runs into a cell where track leaves another by a point.
std::vector<Track> joined(const Constructions& built, const Grid& grid, Cell cell, int point) {
    const Exit beyond = grid.track_exit(cell, point);
    std::vector<Track> found;
    if (grid.contains(beyond.cell))
        for (const Track& piece : built.track_at(beyond.cell))
            if (piece.ends_at(beyond.point)) found.push_back(piece);
    return found;
}

// The track through a station, as wide as the widest coming in, with rails if any of that has them.
Track through(const Constructions& built, const Grid& grid, Cell station) {
    Track found{.cell = station, .ends = built.station_ends(station)};
    bool any = false, rails = false;
    for (const int point : found.ends)
        for (const Track& piece : joined(built, grid, station, point)) {
            found.width = std::max(found.width, piece.width);
            any = true;
            rails = rails || piece.rails;
        }
    found.rails = rails || !any;
    return found;
}

}  // namespace

Rails::Rails(const Constructions& built, const Land& land) : built_(built), grid_(land.grid()), lines_(built, land) {
    for (const Track& piece : built.track()) add(piece, false);
    for (const Cell station : built.every_station_cell()) add(through(built, grid_, station), true);
    for (const auto& [cell, beds] : beds_) {
        const Point middle = grid_.centre(grid_.cell(cell));
        std::uint8_t on = 0;
        for (int side = 0; side < SIDES; ++side)
            if (on_bed(cell, fence_end(middle, side), rules().strays)) on |= static_cast<std::uint8_t>(1 << side);
        if (on != 0) corners_[cell] = on;
    }
}

void Rails::add(const Track& piece, bool station) {
    // A station has its bed though only a guideway may run into it.
    if (piece.bed == TrackBed::TUNNEL || (!piece.rails && !station)) return;
    for (const int point : piece.ends) {
        if (ends_at(piece.cell, point)) continue;
        lay_bed(piece, point);
        if (piece.bed != TrackBed::GROUND || !piece.rails) continue;
        const Exit beyond = grid_.track_exit(piece.cell, point);
        if (built_.shed_at(beyond.cell) != nullptr) continue;
        // Track climbing to a bridge is no level crossing.
        const bool climbs = !station && built_.station_at(beyond.cell) == nullptr &&
                            std::ranges::any_of(joined(built_, grid_, piece.cell, point),
                                                [](const Track& one) { return one.bed == TrackBed::BRIDGE; });
        if (!climbs) leaving_.push_back({grid_.flat(piece.cell), point, rules().spread(piece.width)});
    }
}

// Whether nothing on rails joins track where it leaves a cell.
bool Rails::ends_at(Cell cell, int point) const {
    const Exit beyond = grid_.track_exit(cell, point);
    if (!grid_.contains(beyond.cell)) return true;
    if (built_.is_stop(beyond.cell)) {
        const Ends ends = built_.station_ends(beyond.cell);
        return ends[0] != beyond.point && ends[1] != beyond.point;
    }
    return std::ranges::none_of(joined(built_, grid_, cell, point), &Track::rails);
}

// Once for each cell that meets where the track leaves its own: one beyond a side, two beyond a corner.
void Rails::lay_bed(const Track& piece, int point) {
    const Point middle = grid_.centre(piece.cell), out = grid_.track_points()[static_cast<std::size_t>(point)];
    const Point step = grid_.track_steps()[static_cast<std::size_t>(point)];
    const double far = std::sqrt(step.x * step.x + step.y * step.y);
    const Point spot = {middle.x + out.x, middle.y + out.y}, way = {step.x / far, step.y / far};
    const Bed bed{spot, way, rules().half_bank + rules().spread(piece.width), drawn_by(piece.cell, point)};
    for (const Point off : {Point{-way.x, -way.y}, Point{way.x + way.y, way.y - way.x}, Point{way.x - way.y, way.y + way.x}}) {
        const Cell cell = grid_.cell_at(spot.x + off.x / 8, spot.y + off.y / 8);
        if (grid_.contains(cell)) beds_[grid_.flat(cell)].push_back(bed);
    }
}

// A number for what the track leaving a cell by a point is drawn by there: all the track in the cell, some of which may
// branch off another, and how wide it runs on.
std::uint64_t Rails::drawn_by(Cell cell, int point) const {
    Print all;
    for (const Track& piece : built_.track_at(cell))
        for (const int part : {piece.ends[0], piece.ends[1], static_cast<int>(piece.width), static_cast<int>(piece.rails)}) all.add(part);
    const Cell beyond = grid_.track_exit(cell, point).cell;
    if (built_.is_stop(beyond)) all.add(width_through(built_, grid_, beyond));
    for (const Track& piece : joined(built_, grid_, cell, point)) all.add(piece.rails ? static_cast<int>(piece.width) : 0);
    return all.number();
}

std::uint8_t Rails::corners_on_track(int cell) const {
    const auto found = corners_.find(cell);
    return found == corners_.end() ? 0 : found->second;
}

bool Rails::on_bed(int cell, Point at, double clear) const {
    const auto found = beds_.find(cell);
    return found != beds_.end() && std::ranges::any_of(found->second, [&](const Bed& bed) {
        const double x = at.x - bed.spot.x, y = at.y - bed.spot.y;
        return std::abs(x * bed.way.y - y * bed.way.x) < bed.reach + clear &&
               std::abs(x * bed.way.x + y * bed.way.y) < rules().straight;
    });
}

bool Rails::crosses_bed(int cell, Point from, Point to) const {
    const Point middle = {(from.x + to.x) / 2, (from.y + to.y) / 2};
    if (!on_bed(cell, middle, std::hypot(to.x - from.x, to.y - from.y) / 2)) return false;
    for (const Near& near : grid_.within(grid_.cell(cell), 1))
        for (const std::vector<Point>& track : tracks_in(near.cell))
            for (std::size_t i = 1; i < track.size(); ++i)
                if (apart(from, to, track[i - 1], track[i]) < rules().half_bank) return true;
    return false;
}

const std::vector<std::vector<Point>>& Rails::tracks_in(Cell cell) const {
    const auto [kept, fresh] = tracks_.try_emplace(grid_.flat(cell));
    if (fresh) {
        const Point middle = grid_.centre(cell);
        for (const Lanes& lanes : lines_.at(cell)) {
            if (lanes.piece.bed == TrackBed::TUNNEL) continue;
            for (const Path3& path : lanes.paths) {
                std::vector<Point>& track = kept->second.emplace_back();
                for (const Spot3& spot : path) track.push_back({middle.x + spot.x / CELL_METRES, middle.y + spot.y / CELL_METRES});
            }
        }
    }
    return kept->second;
}

int Rails::fence_on_track(int cell, int side) const {
    if (!beds_.contains(cell)) return 0;
    const Point middle = grid_.centre(grid_.cell(cell)), a = fence_end(middle, side), b = fence_end(middle, side + 1);
    const auto at = [&](std::size_t length) {
        const double share = static_cast<double>(length) / LENGTHS.size();
        return Point{a.x + (b.x - a.x) * share, a.y + (b.y - a.y) * share};
    };
    int on = 0;
    for (std::size_t length = 0; length < LENGTHS.size(); ++length)
        if (crosses_bed(cell, at(length), at(length + 1))) on |= LENGTHS[length];
    return on;
}

std::uint64_t Rails::print(int cell) const {
    const auto found = beds_.find(cell);
    std::uint64_t all = 0;
    if (found != beds_.end())
        for (const Bed& bed : found->second) {
            Print one;
            for (const double part : {bed.spot.x, bed.spot.y, bed.way.x, bed.way.y, bed.reach}) one.add(part);
            one.add(bed.drawn);
            all += one.number();
        }
    return all;
}

TrackWidth width_through(const Constructions& built, const Grid& grid, Cell station) {
    return through(built, grid, station).width;
}

bool House::holds(Point at) const {
    const double x = at.x - spot.x, y = at.y - spot.y;
    const double behind = x * back.x + y * back.y, aside = y * back.x - x * back.y;
    return behind > 0 && behind < deep && std::abs(aside) < along;
}

int shown_level(const Constructions& built, const Stations& stations, Cell cell) {
    const Cell main = built.main_station(cell).value_or(cell);
    const int most = static_cast<int>(rules().reaches.size());
    return std::max(1, std::min(stations.level(main), most) - (main == cell ? 0 : 1));
}

std::optional<House> house_at(const Constructions& built, const Grid& grid, const Stations& stations, Cell cell,
                              double viewer) {
    if (built.station_at(cell) == nullptr) return std::nullopt;
    const Ends ends = built.station_ends(cell);
    const Point a = grid.track_steps()[static_cast<std::size_t>(ends[0])];
    const Point b = grid.track_steps()[static_cast<std::size_t>(ends[1])];
    const double far = std::hypot(b.x - a.x, b.y - a.y);
    Point back = {-(b.y - a.y) / far, (b.x - a.x) / far};
    // Away from the viewer, or to their left of track running straight towards them.
    const Point towards = {std::cos(radians(viewer)), std::sin(radians(viewer))};
    const double nearer = back.x * towards.x + back.y * towards.y, right = back.x * towards.y - back.y * towards.x;
    if (std::abs(nearer) < 1e-6 ? right > 0 : nearer > 0) back = {-back.x, -back.y};
    const double out = rules().spread(width_through(built, grid, cell), true);
    const auto& [along, deep] = rules().reaches[static_cast<std::size_t>(shown_level(built, stations, cell) - 1)];
    const Point middle = grid.centre(cell);
    return House{{middle.x + back.x * out, middle.y + back.y * out}, back, along / rules().metres, deep / rules().metres};
}

}  // namespace rail::streets
