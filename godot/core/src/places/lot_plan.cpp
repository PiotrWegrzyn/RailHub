#include "lot_plan.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>

#include "../tables.hpp"

namespace rail::places {

namespace {

const Value& rule(const char* constant) { return table("lots", constant); }

const double SQRT3 = std::sqrt(3.0);

template <class T>
std::vector<T> listed_as(const List& read) {
    std::vector<T> found;
    for (const Value& one : read) found.push_back(lot_from(one));
    return found;
}

}  // namespace

std::set<Lot> start_lots(const Grid& grid) {
    std::set<Lot> found;
    if (grid.edge_normals().size() == 4) {
        for (int q = -1; q <= 1; ++q)
            for (int r = -1; r <= 1; ++r) found.insert({q, r});
        return found;
    }
    for (const Value& one : rule("START_LOTS").list()) found.insert(lot_from(one));
    return found;
}

LotPlan LotPlan::of_new_game(const std::string& map, const PlaceMap& place) {
    const Grid& grid = place.middle().grid();
    const auto lots = static_cast<double>(start_lots(grid).size());
    const auto plan = [&](double cells, Cell middle) {
        // A hexagonal lot covers three squares of its radius; a square one is a whole number of cells across.
        const double radius = grid.edge_normals().size() == 4 ? std::nearbyint(std::sqrt(cells / lots)) / 2 : std::sqrt(cells / lots / 3);
        return LotPlan(radius, {middle.row - (middle.row & 1), middle.col}, place.middle().shared_grid());
    };
    Cell middle = {grid.rows() / 2, grid.cols() / 2};
    if (map == ANYWHERE) return plan(grid.count() * table("tilemap", "START_SHARE").real(), middle);
    if (const Value* start = start_map(map).find("start")) {
        const Point km = bounds_from(place.middle().bounds).to_km({(*start)[0].real(), (*start)[1].real()});
        middle = grid.cell_at(km.x / grid.km_per_cell(), km.y / grid.km_per_cell());
    }
    return plan(rule("START_CELLS").real(), middle);
}

// A square lot an even number of cells across begins half a cell up and left of its middle cell's middle, so that its
// sides run between cells.
Point LotPlan::origin() const {
    const Point from = grid_->centre(middle_);
    if (!squares() || std::fmod(2 * radius_, 2.0) != 0.0) return from;
    return {from.x - 0.5, from.y - 0.5};
}

Point LotPlan::centre(Lot lot) const {
    const Point from = origin();
    if (squares()) return {from.x + 2 * radius_ * lot.q, from.y + 2 * radius_ * lot.r};
    return {from.x + radius_ * SQRT3 * (lot.q + lot.r / 2.0), from.y + radius_ * 1.5 * lot.r};
}

std::vector<Point> LotPlan::corners(Lot lot) const {
    const Point at = centre(lot);
    if (squares())
        return {{at.x + radius_, at.y - radius_}, {at.x + radius_, at.y + radius_}, {at.x - radius_, at.y + radius_}, {at.x - radius_, at.y - radius_}};
    std::vector<Point> found;
    for (int i = 0; i < 6; ++i) {
        const double angle = (60.0 * i - 30.0) * (std::numbers::pi / 180);
        found.push_back({at.x + radius_ * std::cos(angle), at.y + radius_ * std::sin(angle)});
    }
    return found;
}

Lot LotPlan::lot_at(Point point) const {
    const Point from = origin();
    if (squares())
        return {static_cast<int>(std::floor((point.x - from.x) / (2 * radius_) + 0.5)), static_cast<int>(std::floor((point.y - from.y) / (2 * radius_) + 0.5))};
    const double x = (point.x - from.x) / radius_, y = (point.y - from.y) / radius_;
    const double q = SQRT3 / 3 * x - y / 3, r = 2.0 / 3 * y, s = -q - r;
    const double near_q = std::nearbyint(q), near_r = std::nearbyint(r), near_s = std::nearbyint(s);
    const double off_q = std::abs(near_q - q), off_r = std::abs(near_r - r), off_s = std::abs(near_s - s);
    if (off_q > off_r && off_q > off_s) return {static_cast<int>(-near_r - near_s), static_cast<int>(near_r)};
    if (off_r > off_s) return {static_cast<int>(near_q), static_cast<int>(-near_q - near_s)};
    return {static_cast<int>(near_q), static_cast<int>(near_r)};
}

Cell LotPlan::cell_at(Lot lot) const {
    const Point at = centre(lot);
    if (squares()) return grid_->cell_at(at.x, at.y);
    const int row = static_cast<int>(std::nearbyint((at.y - grid_->centre({0, 0}).y) / grid_->row_step()));
    return {row, static_cast<int>(std::nearbyint(at.x - 0.5 - 0.5 * (row & 1)))};
}

Window LotPlan::window_of(const std::set<Lot>& lots) const {
    const double first = grid_->centre({0, 0}).y;
    std::vector<double> xs, ys;
    for (const Lot lot : lots)
        for (const Point& corner : corners(lot)) {
            xs.push_back(corner.x);
            ys.push_back((corner.y - first) / grid_->row_step());
        }
    const auto [west, east] = std::ranges::minmax(xs);
    const auto [north, south] = std::ranges::minmax(ys);
    const int left = static_cast<int>(std::floor(west - 1)), right = static_cast<int>(std::ceil(east));
    int top = static_cast<int>(std::floor(north)) - 1;
    top -= top & 1;
    const int bottom = static_cast<int>(std::ceil(south)) + 1;
    return {top, left, bottom - top + 1, right - left + 1};
}

std::vector<Lot> LotPlan::lots_in(Window window) const {
    std::vector<Lot> found;
    found.reserve(static_cast<std::size_t>(window.rows * window.cols));
    for (int row = 0; row < window.rows; ++row)
        for (int col = 0; col < window.cols; ++col) found.push_back(lot_at(grid_->centre({row + window.top, col + window.left})));
    return found;
}

Land LotPlan::land_of(const std::set<Lot>& owned, const PlaceMap& place) const {
    const Window window = window_of(owned);
    Land found = place.window(window);
    for (const Lot lot : lots_in(window)) found.locked.push_back(!owned.contains(lot));
    if (std::ranges::find(found.locked, 1) == found.locked.end()) found.locked.clear();
    return found;
}

double LotPlan::land_share(Lot lot, const PlaceMap& place) const {
    const Window window = window_of({lot});
    const std::vector<Lot> lots = lots_in(window);
    const Land there = place.window(window);
    int all = 0, land = 0;
    for (std::size_t at = 0; at < lots.size(); ++at) {
        if (lots[at] != lot) continue;
        ++all;
        land += there.terrain[at] == static_cast<int>(Terrain::LAND);
    }
    return static_cast<double>(land) / std::max(all, 1);
}

std::vector<Lot> LotPlan::offers(const std::set<Lot>& owned, const PlaceMap& place) const {
    static const double LEAST = rule("LEAST_LAND").real();
    static const std::vector<Lot> BY_SIDE = {{1, 0}, {0, -1}, {-1, 0}, {0, 1}};
    std::vector<Lot> around = BY_SIDE;
    if (!squares()) around = listed_as<Lot>(rule("AROUND").list());
    std::set<Lot> beside;
    for (const Lot lot : owned)
        for (const Lot step : around)
            if (const Lot near = {lot.q + step.q, lot.r + step.r}; !owned.contains(near)) beside.insert(near);
    std::vector<Lot> found;
    for (const Lot lot : beside)
        if (land_share(lot, place) >= LEAST) found.push_back(lot);
    return found;
}

}  // namespace rail::places
