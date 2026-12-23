#include "sheds.hpp"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <string>

#include "../sums.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

double real(const char* name) {
    return table("sheds", name).real();
}

}  // namespace

std::vector<int> stalls(int level) {
    const int middle = static_cast<int>(table("sheds", "STALL_HEADINGS").list().size()) / 2;
    std::vector<int> found;
    for (const Value& one : table("sheds", "BUILT")[std::to_string(level)].list()) found.push_back(static_cast<int>(one.integer()));
    std::sort(found.begin(), found.end(), [&](int a, int b) {
        return std::pair(std::abs(a - middle), a) < std::pair(std::abs(b - middle), b);
    });
    return found;
}

int lead_end(const Grid& grid, const Constructions& built, Cell shed) {
    const Ends ends = built.station_ends(shed);
    for (const int end : ends) {
        const Exit beyond = grid.track_exit(shed, end);
        if (!grid.contains(beyond.cell)) continue;
        if (built.is_stop(beyond.cell)) {
            const Ends theirs = built.station_ends(beyond.cell);
            if (theirs[0] == beyond.point || theirs[1] == beyond.point) return end;
            continue;
        }
        for (const Track& piece : built.track_at(beyond.cell))
            if (piece.ends_at(beyond.point)) return end;
    }
    const Point centre = grid.centre(shed);
    const Annex* annex = built.shed_at(shed);
    Point towards = centre;
    double least = INFINITY;
    for (const Cell own : annex == nullptr ? std::vector<Cell>{shed} : built.station_cells(annex->station))
        if (const double away = distance(grid.centre(own), centre); away < least) {
            least = away;
            towards = grid.centre(own);
        }
    const auto away = [&](int end) {
        const Point point = grid.track_points()[static_cast<std::size_t>(end)];
        return distance({centre.x + point.x, centre.y + point.y}, towards);
    };
    return away(ends[1]) < away(ends[0]) ? ends[1] : ends[0];
}

StallWay stall_way(const Grid& grid, const Constructions& built, Cell shed, int stall) {
    const Point centre = grid.centre(shed);
    const Point lead = grid.track_points()[static_cast<std::size_t>(lead_end(grid, built, shed))];
    const double angle = std::atan2(lead.y, lead.x), size = real("ROUNDHOUSE_SIZE");
    // u runs along the lead and v across it, in the roundhouse's own measure.
    const auto on_map = [&](double u, double v) {
        const double c = std::cos(angle), s = std::sin(angle);
        return Point{centre.x + size * (u * c - v * s), centre.y + size * (u * s + v * c)};
    };
    const double heading = table("sheds", "STALL_HEADINGS")[stall].real();
    const Value& turntable = table("sheds", "TURNTABLE");
    const double du = turntable[0].real(), dv = turntable[1].real();
    const double c = std::cos(heading), s = std::sin(heading), from = real("STALL_FROM"), to = real("STALL_TO");
    return {on_map(du + to * c, dv + to * s), on_map(du + from * c, dv + from * s), on_map(du, dv)};
}

std::vector<Point> standing_in(const Grid& grid, const Constructions& built, Cell shed, int stall) {
    const auto [back, door, turntable] = stall_way(grid, built, shed, stall);
    const double length = distance(door, turntable), share = real("NOSE") / (length != 0.0 ? length : 1.0);
    return {back, door, {door.x + (turntable.x - door.x) * share, door.y + (turntable.y - door.y) * share}};
}

}  // namespace rail
