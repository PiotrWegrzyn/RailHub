#include "lot_plan.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>

#include "../tables.hpp"

namespace rail::places {

namespace {

const Value& rule(const char* constant) { return table("lots", constant); }

const double SQRT3 = std::sqrt(3.0);

}  // namespace

std::set<Lot> start_lots() {
    std::set<Lot> found;
    for (const Value& one : rule("START_LOTS").list()) found.insert(lot_from(one));
    return found;
}

LotPlan LotPlan::of_new_game(const std::string& map, const PlaceMap& place) {
    const Grid& grid = place.middle().grid();
    const auto plan = [&](double cells, Cell middle) {  // a lot covers about three squares of its radius
        const double radius = std::sqrt(cells / static_cast<double>(start_lots().size()) / 3);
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

Point LotPlan::centre(Lot lot) const {
    const Point from = grid_->centre(middle_);
    return {from.x + radius_ * SQRT3 * (lot.q + lot.r / 2.0), from.y + radius_ * 1.5 * lot.r};
}

std::vector<Point> LotPlan::corners(Lot lot) const {
    const Point at = centre(lot);
    std::vector<Point> found;
    for (int i = 0; i < 6; ++i) {
        const double angle = (60.0 * i - 30.0) * (std::numbers::pi / 180);
        found.push_back({at.x + radius_ * std::cos(angle), at.y + radius_ * std::sin(angle)});
    }
    return found;
}

Lot LotPlan::lot_at(Point point) const {
    const Point from = grid_->centre(middle_);
    const double x = (point.x - from.x) / radius_, y = (point.y - from.y) / radius_;
    const double q = SQRT3 / 3 * x - y / 3, r = 2.0 / 3 * y, s = -q - r;
    const double near_q = std::nearbyint(q), near_r = std::nearbyint(r), near_s = std::nearbyint(s);
    const double off_q = std::abs(near_q - q), off_r = std::abs(near_r - r), off_s = std::abs(near_s - s);
    if (off_q > off_r && off_q > off_s) return {static_cast<int>(-near_r - near_s), static_cast<int>(near_r)};
    if (off_r > off_s) return {static_cast<int>(near_q), static_cast<int>(-near_q - near_s)};
    return {static_cast<int>(near_q), static_cast<int>(near_r)};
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
    std::set<Lot> beside;
    for (const Lot lot : owned)
        for (const Value& step : rule("AROUND").list())
            if (const Lot near = {lot.q + lot_from(step).q, lot.r + lot_from(step).r}; !owned.contains(near)) beside.insert(near);
    std::vector<Lot> found;
    for (const Lot lot : beside)
        if (land_share(lot, place) >= LEAST) found.push_back(lot);
    return found;
}

}  // namespace rail::places
