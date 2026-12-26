#include "spots.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <numbers>

namespace rail {

namespace {

// How far from its cell's middle a building taking one sixth stands, and the sixths of one taking
// more, in cells.
constexpr double SIXTH_RADIUS = 0.25;
constexpr double SLOT_RADIUS = 0.3;
// How far from the middle of a single track a building stands at least, and how much further for
// each track more.
constexpr double TRACK_CLEARANCE = 0.25;
constexpr double DOUBLE_CLEARANCE = 0.0342;
constexpr double MAX_TURN = 60.0 - 1e-6;
// How hard a minor river runs through the sixth facing the edge it leaves by, as track running
// through one counts.
constexpr int RIVER_PAST = 2;

using Past = std::array<int, SIXTHS>;

int first_edge(Cell cell) { return (cell.row * 7 + cell.col * 13) % SIXTHS; }

// How hard track runs past each sixth: 2 through it, out by the middle of its edge, 1 along its side,
// out by a corner, and 1 in the sixth a sharp bend cuts into.
Past track_past(const Grid& grid, const std::vector<Ends>& pieces) {
    Past past{};
    std::set<int> points;
    for (const Ends& ends : pieces) points.insert(ends.begin(), ends.end());
    const int count = grid.track_point_count();
    for (const int point : points) {
        const int half = point * SIXTHS * 2 / count, side = half / 2;
        if (half % 2 != 0) {
            ++past[static_cast<std::size_t>(side)];
            ++past[static_cast<std::size_t>((side + 1) % SIXTHS)];
        } else {
            past[static_cast<std::size_t>(side)] += 2;
        }
    }
    for (const auto& [start, end] : pieces) {
        if (grid.track_turn(start, end) < MAX_TURN) continue;
        const int inside = (start + end) / 2 + (std::abs(end - start) > count / 2 ? count / 2 : 0);
        const int half = inside % count * SIXTHS * 2 / count;
        if (half % 2 == 0) ++past[static_cast<std::size_t>(half / 2)];
    }
    return past;
}

std::vector<int> side_by_side(const std::vector<int>& ring, const std::set<int>& taken, const Past& past, int space) {
    std::vector<int> best;
    int least = std::numeric_limits<int>::max();
    for (int start = 0; start < SIXTHS; ++start) {
        std::vector<int> run;
        int hard = 0;
        bool free = true;
        for (int step = 0; step < space; ++step) {
            const int side = ring[static_cast<std::size_t>((start + step) % SIXTHS)];
            run.push_back(side);
            hard += past[static_cast<std::size_t>(side)];
            free = free && !taken.contains(side);
        }
        if (free && hard < least) {
            least = hard;
            best = run;
        }
    }
    if (!best.empty() || space == 0) return best;
    for (const int side : ring)
        if (!taken.contains(side)) best.push_back(side);
    best.insert(best.end(), ring.begin(), ring.end());
    best.resize(static_cast<std::size_t>(space));
    return best;
}

int space_of(const Constructions& built, const Construction& one) {
    const auto* track = std::get_if<Track>(&one);
    return track != nullptr ? static_cast<int>(track->width) : built.room_needed(one);
}

bool among(const std::vector<Half>& halves, const Half& half) {
    return std::any_of(halves.begin(), halves.end(), [&](const Half& one) {
        return one.layout == half.layout && one.sixths == half.sixths;
    });
}

// The spot moved straight away from any track through the cell until it stands clear of it.
Point clear_of_track(const Constructions& built, const Grid& grid, Cell cell, Point spot) {
    const std::vector<Track> pieces = built.track_at(cell);
    if (pieces.empty()) return spot;
    const Point middle = grid.centre(cell);
    for (int round = 0; round < 3; ++round) {
        double nearest = std::numeric_limits<double>::infinity();
        Point away;
        for (const Track& piece : pieces) {
            const double clearance = TRACK_CLEARANCE + DOUBLE_CLEARANCE * (static_cast<int>(piece.width) - 1);
            for (const int point : piece.ends) {
                const Point step = grid.track_steps()[static_cast<std::size_t>(point)];
                // By way of the middle, as the Python game goes: the last bits this loses decide to which side a building
                // steps that stands exactly between two tracks.
                const double dx = middle.x + step.x / 2 - middle.x, dy = middle.y + step.y / 2 - middle.y;
                const double length = std::hypot(dx, dy);
                const double t =
                    std::clamp(((spot.x - middle.x) * dx + (spot.y - middle.y) * dy) / (length * length), 0.0, 1.0);
                const Point on = {middle.x + dx * t, middle.y + dy * t};
                const double gap = std::hypot(spot.x - on.x, spot.y - on.y);
                if (gap - clearance >= nearest) continue;
                nearest = gap - clearance;
                away = gap > 1e-6 ? Point{(spot.x - on.x) / gap, (spot.y - on.y) / gap}
                                  : Point{-dy / length, dx / length};
            }
        }
        if (nearest >= 0) break;
        spot = {spot.x - away.x * nearest, spot.y - away.y * nearest};
    }
    return spot;
}

// On a grid whose cells have places of their own: every building takes the first run of free places that track does
// not run through, the driest first, those taking a row of three before the rest. Which run is tried first differs
// from cell to cell.
std::vector<Taken> laid_in_places(const Constructions& built, const Land& land, Cell cell) {
    const Grid& grid = land.grid();
    const std::vector<Construction>& standing = built.at(cell);
    std::vector<Taken> found(standing.size());
    const int places = grid.places();
    const std::vector<int> under = built.places_under(cell);
    std::vector<int> hard(static_cast<std::size_t>(places), 0);
    for (const int place : under) hard[static_cast<std::size_t>(place)] += places;
    // A minor river runs from the middle place out through the one by the side it leaves the cell at.
    static constexpr int MIDDLE = 4, BY_SIDE[] = {5, 1, 3, 7};
    const int links = land.stream[static_cast<std::size_t>(grid.flat(cell))];
    for (int edge = 0; edge < static_cast<int>(grid.edge_normals().size()); ++edge)
        if (links >> edge & 1)
            for (const int place : {MIDDLE, BY_SIDE[edge]}) hard[static_cast<std::size_t>(place)] += RIVER_PAST;
    std::set<int> taken;
    const auto turn = static_cast<std::size_t>(cell.row * 7 + cell.col * 13);
    const auto take = [&](std::size_t i, int space) {
        if (space >= places) {
            for (int place = 0; place < places; ++place) found[i].sixths.push_back(place);
            return;
        }
        const std::vector<Grid::Run> runs = grid.runs_of(space);
        const Grid::Run* best = nullptr;
        int least = std::numeric_limits<int>::max();
        // Runs as good as each other are tried from a different one in each cell.
        for (std::size_t from = 0; from < runs.size();) {
            std::size_t to = from;
            while (to < runs.size() && runs[to].rank == runs[from].rank) ++to;
            for (std::size_t n = 0; n < to - from; ++n) {
                const Grid::Run& run = runs[from + (n + turn) % (to - from)];
                if (std::ranges::any_of(run.places, [&](int place) { return taken.contains(place); })) continue;
                int sum = 0;
                for (const int place : run.places) sum += hard[static_cast<std::size_t>(place)];
                if (sum < least) {
                    least = sum;
                    best = &run;
                }
            }
            from = to;
        }
        if (best != nullptr) {
            found[i] = {best->places, best->layout};
        } else {
            for (int place = 0; place < places && static_cast<int>(found[i].sixths.size()) < space; ++place)
                if (!taken.contains(place) && hard[static_cast<std::size_t>(place)] < places) found[i].sixths.push_back(place);
            for (int place = 0; place < places && static_cast<int>(found[i].sixths.size()) < space; ++place)
                if (!taken.contains(place) && hard[static_cast<std::size_t>(place)] >= places) found[i].sixths.push_back(place);
            for (int place = 0; static_cast<int>(found[i].sixths.size()) < space; ++place) found[i].sixths.push_back(place % places);
        }
        taken.insert(found[i].sixths.begin(), found[i].sixths.end());
    };
    for (const bool rows : {true, false})
        for (std::size_t i = 0; i < standing.size(); ++i) {
            if (std::holds_alternative<Track>(standing[i])) continue;
            const auto* building = std::get_if<Building>(&standing[i]);
            if ((building != nullptr && takes_half(building->kind)) == rows) take(i, built.room_needed(standing[i]));
        }
    return found;
}

}  // namespace

std::vector<Taken> laid_out(const Constructions& built, const Land& land, Cell cell) {
    const Grid& grid = land.grid();
    const std::vector<Construction>& standing = built.at(cell);
    std::vector<int> ring;
    for (int slot = 0; slot < SIXTHS; ++slot) ring.push_back((first_edge(cell) + slot) % SIXTHS);
    std::vector<Taken> found(standing.size());
    if (!grid.runs_of(1).empty()) return laid_in_places(built, land, cell);

    std::vector<Ends> pieces;
    for (const Track& piece : built.track_at(cell)) pieces.push_back(piece.ends);
    Past past = track_past(grid, pieces);
    const int links = land.stream[static_cast<std::size_t>(grid.flat(cell))];
    const auto wet = [links](int side) { return (links >> side & 1) != 0; };
    for (int side = 0; side < SIXTHS; ++side)
        if (wet(side)) past[static_cast<std::size_t>(side)] += RIVER_PAST;

    // Each layout's halves in turn, the one tried first differing from cell to cell, the driest first.
    std::vector<Half> tried;
    const std::vector<Half> halves = clear_halves(grid, {});
    for (std::size_t from = 0; from < halves.size();) {
        std::size_t to = from;
        while (to < halves.size() && halves[to].layout == halves[from].layout) ++to;
        const std::size_t many = to - from, turn = static_cast<std::size_t>(cell.row * 7 + cell.col * 13) % many;
        for (std::size_t i = 0; i < many; ++i) tried.push_back(halves[from + (turn + i) % many]);
        from = to;
    }
    const auto wetness = [&](const Half& half) { return std::count_if(half.sixths.begin(), half.sixths.end(), wet); };
    std::stable_sort(tried.begin(), tried.end(),
                     [&](const Half& one, const Half& other) { return wetness(one) < wetness(other); });
    const std::vector<Half> clear = built.clear_halves(cell);

    std::set<int> taken;
    std::vector<bool> placed(standing.size(), false);
    for (std::size_t i = 0; i < standing.size(); ++i) {
        const auto* building = std::get_if<Building>(&standing[i]);
        if (building == nullptr || rules_of(building->kind).space != SIXTHS / 2) continue;
        const Half* best = nullptr;
        bool best_clear = false;
        for (const Half& half : tried) {
            if (std::any_of(half.sixths.begin(), half.sixths.end(), [&](int side) { return taken.contains(side); }))
                continue;
            const bool is_clear = among(clear, half);
            if (best == nullptr || (is_clear && !best_clear)) {
                best = &half;
                best_clear = is_clear;
            }
        }
        if (best == nullptr) continue;
        found[i] = {best->sixths, best->layout};
        taken.insert(best->sixths.begin(), best->sixths.end());
        placed[i] = true;
    }
    for (std::size_t i = 0; i < standing.size(); ++i) {
        if (placed[i] || std::holds_alternative<Track>(standing[i])) continue;
        found[i].sixths = side_by_side(ring, taken, past, space_of(built, standing[i]));
        taken.insert(found[i].sixths.begin(), found[i].sixths.end());
    }
    return found;
}

std::vector<Spot> spots(const Constructions& built, const Land& land, Cell cell) {
    const Grid& grid = land.grid();
    const std::vector<Construction>& standing = built.at(cell);
    const std::vector<Taken> taken = laid_out(built, land, cell);
    const Point middle = grid.centre(cell);
    const bool in_places = !grid.runs_of(1).empty();
    std::vector<Spot> found;
    int first = 0;
    for (std::size_t i = 0; i < standing.size(); ++i) {
        const int start = first;
        first += space_of(built, standing[i]);
        const auto* building = std::get_if<Building>(&standing[i]);
        if (building == nullptr) continue;
        Spot spot{.building = *building, .at = {}, .look = cell.row * 7 + cell.col * 13 + start, .layout = taken[i].layout};
        double x = 0.0, y = 0.0;
        const auto many = static_cast<double>(taken[i].sixths.size());
        if (in_places) {
            // In the middle of the places it takes, and facing the way they lie from the cell's middle.
            const std::vector<Point> points = grid.place_points();
            for (const int place : taken[i].sixths) {
                x += points[static_cast<std::size_t>(place)].x;
                y += points[static_cast<std::size_t>(place)].y;
            }
            spot.facing = std::hypot(x, y) < 1e-6 ? 0.0 : std::atan2(y, x);
            spot.at = {middle.x + x / many, middle.y + y / many};
            found.push_back(std::move(spot));
            continue;
        }
        for (const int side : taken[i].sixths) {
            x += std::cos(2 * std::numbers::pi * side / SIXTHS);
            y += std::sin(2 * std::numbers::pi * side / SIXTHS);
        }
        const double radius = taken[i].sixths.size() == 1 ? SIXTH_RADIUS : SLOT_RADIUS;
        spot.facing = std::hypot(x, y) < 1e-6 ? 0.0 : std::atan2(y, x);
        spot.at = {middle.x + radius * x / many, middle.y + radius * y / many};
        if (static_cast<int>(taken[i].sixths.size()) < SIXTHS) spot.at = clear_of_track(built, grid, cell, spot.at);
        found.push_back(std::move(spot));
    }
    return found;
}

}  // namespace rail
