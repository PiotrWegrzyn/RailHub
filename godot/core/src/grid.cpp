#include "grid.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <unordered_map>
#include <unordered_set>

namespace rail {

namespace {

const double HEX_RADIUS = 1.0 / std::sqrt(3.0);
const double HEX_ROW_STEP = 1.5 * HEX_RADIUS;

// So many points at even steps across a cell one unit wide, from its middle.
std::vector<double> spread(int count) {
    std::vector<double> found;
    for (int i = 0; i < count; ++i) found.push_back((i + 0.5) / count - 0.5);
    return found;
}

int at_least_one(double count) { return std::max(1, static_cast<int>(std::nearbyint(count))); }

class HexGrid final : public Grid {
public:
    HexGrid(int rows, int cols, double km) : Grid(rows, cols, km) {}

    static std::shared_ptr<const Grid> covering(double width, double height, double km) {
        const int rows = std::max(1, static_cast<int>(std::nearbyint((height - 2 * HEX_RADIUS) / HEX_ROW_STEP)) + 1);
        return std::make_shared<HexGrid>(rows, at_least_one(width - 0.5), km);
    }

    std::string_view kind() const override { return "hex"; }

    Point size() const override { return {cols_ + 0.5, 2 * HEX_RADIUS + (rows_ - 1) * HEX_ROW_STEP}; }

    Point centre(Cell cell) const override {
        return {cell.col + 0.5 + 0.5 * (cell.row & 1), HEX_RADIUS + cell.row * HEX_ROW_STEP};
    }
    double row_step() const override { return HEX_ROW_STEP; }

    Cell cell_at(double x, double y) const override {
        const double px = x - 0.5, py = y - HEX_RADIUS;
        const double q = px - py / std::sqrt(3.0);
        const double r = py * 2 / std::sqrt(3.0);
        const double s = -q - r;
        double round_q = std::nearbyint(q), round_r = std::nearbyint(r);
        const double round_s = std::nearbyint(s);
        const double error_q = std::abs(round_q - q), error_r = std::abs(round_r - r);
        const double error_s = std::abs(round_s - s);
        if (error_q > error_r && error_q > error_s)
            round_q = -round_r - round_s;
        else if (error_r > error_s)
            round_r = -round_q - round_s;
        const int row = static_cast<int>(round_r);
        return {row, static_cast<int>(round_q) + (row - (row & 1)) / 2};
    }

    int steps_between(Cell one, Cell other) const override {
        const auto along = [](Cell cell) { return cell.col - (cell.row - (cell.row & 1)) / 2; };
        const int q = along(other) - along(one), r = other.row - one.row;
        return std::max({std::abs(q), std::abs(r), std::abs(q + r)});
    }

    std::vector<Point> corners(Cell cell) const override {
        const Point middle = centre(cell);
        std::vector<Point> found;
        for (int i = 0; i < 6; ++i) {
            const double angle = (60.0 * i - 30.0) * std::numbers::pi / 180;
            found.push_back({middle.x + HEX_RADIUS * std::cos(angle), middle.y + HEX_RADIUS * std::sin(angle)});
        }
        return found;
    }

    int places() const override { return 6; }
    std::vector<int> places_under(const std::set<int>&) const override { return {}; }
    int track_places(int tracks, const std::set<int>&) const override { return tracks; }
    std::vector<Run> runs_of(int) const override { return {}; }
    double place_size() const override { return 0.5; }
    std::vector<Point> place_points() const override {
        std::vector<Point> found;
        for (int i = 0; i < 6; ++i) {
            const double angle = 60.0 * i * std::numbers::pi / 180;
            found.push_back({0.25 * std::cos(angle), 0.25 * std::sin(angle)});
        }
        return found;
    }

    std::vector<Point> samples() const override {
        std::vector<Point> found;
        for (const double down : spread(5))
            for (const double x : spread(5)) {
                const double y = down * 2 * HEX_RADIUS;
                if (std::abs(y) < HEX_RADIUS - std::abs(x) / std::sqrt(3.0) - 1e-9) found.push_back({x, y});
            }
        return found;
    }

protected:
    const Ways& ways() const override {
        static const Ways found = [this] {
            std::vector<Point> normals;
            for (int i = 0; i < 6; ++i) {
                const double angle = 60.0 * i * std::numbers::pi / 180;
                normals.push_back({std::cos(angle), std::sin(angle)});
            }
            return worked_out(*this, normals, 1.0 / 3.0, true);
        }();
        return found;
    }

    std::span<const Cell> steps_of(int row) const override {
        static constexpr Cell EVEN[] = {{0, 1}, {-1, 0}, {-1, -1}, {0, -1}, {1, -1}, {1, 0}};
        static constexpr Cell ODD[] = {{0, 1}, {-1, 1}, {-1, 0}, {0, -1}, {1, 0}, {1, 1}};
        return row & 1 ? std::span<const Cell>(ODD) : std::span<const Cell>(EVEN);
    }
};

class SquareGrid final : public Grid {
public:
    static constexpr int SIDE = 3, SMALL = 7, MIDDLE = 4;

    // With `fine` above one it is the grid of small squares of a map of squares, so many to a cell's side.
    SquareGrid(int rows, int cols, double km, int fine = 1) : Grid(rows, cols, km), fine_(fine), unit_(1.0 / fine) {}

    static std::shared_ptr<const Grid> covering(double width, double height, double km) {
        return std::make_shared<SquareGrid>(at_least_one(height), at_least_one(width), km);
    }

    std::string_view kind() const override { return "square"; }
    Point size() const override { return {cols_ * unit_, rows_ * unit_}; }
    Point centre(Cell cell) const override {
        return {(cell.col + shift()) * unit_, (cell.row + shift()) * unit_};
    }
    double row_step() const override { return unit_; }
    Cell cell_at(double x, double y) const override {
        if (fine_ == 1) return {static_cast<int>(std::floor(y)), static_cast<int>(std::floor(x))};
        return {static_cast<int>(std::floor(y * fine_ + 0.5)), static_cast<int>(std::floor(x * fine_ + 0.5))};
    }
    int steps_between(Cell one, Cell other) const override { return ring(other.row - one.row, other.col - one.col); }
    std::vector<Point> corners(Cell cell) const override {
        const Point middle = centre(cell);
        const double half = unit_ / 2;
        return {{middle.x - half, middle.y - half}, {middle.x + half, middle.y - half}, {middle.x + half, middle.y + half},
                {middle.x - half, middle.y + half}};
    }

    std::shared_ptr<const Grid> finer() const override {
        if (fine_ > 1) return nullptr;
        const std::lock_guard lock(made_);
        if (finer_ == nullptr) finer_ = std::make_shared<SquareGrid>(rows_ * SMALL, cols_ * SMALL, km_per_cell_, SMALL);
        return finer_;
    }
    int fine() const override { return fine_; }
    Cell home(Cell cell) const override {
        if (fine_ == 1) return cell;
        const auto whole = [&](int at) { return at >= 0 ? at / fine_ : -((-at + fine_ - 1) / fine_); };
        return {whole(cell.row), whole(cell.col)};
    }
    int place_of(Cell cell) const override {
        if (fine_ == 1) return -1;
        const Cell in = home(cell);
        const int down = cell.row - in.row * fine_, across = cell.col - in.col * fine_;
        return down == 0 || across == 0 ? -1 : (down - 1) / 2 * SIDE + (across - 1) / 2;
    }

    // A cell is seven small squares across: half of one along each side for the street it shares with its neighbour,
    // and a block of six by six between them, which is three rows of three places of two by two. Track is one small
    // square wide, or two when it is quadruple, and runs through the middle row or column of places, which it takes
    // whatever its width.
    int places() const override { return fine_ > 1 ? 0 : SIDE * SIDE; }
    // The railway lies on the small squares, and what places it takes is worked out from those (Constructions).
    std::vector<int> places_under(const std::set<int>&) const override { return {}; }
    int track_places(int, const std::set<int>&) const override { return 0; }
    // Three in a row lie along the north or the south side, or the middle, or stand along the west or the east one; two
    // lie or stand side by side; one stands by a street before the middle of the block.
    std::vector<Run> runs_of(int places) const override {
        if (fine_ > 1) return {};
        if (places == SIDE)
            return {{"lying", {0, 1, 2}, 0}, {"lying", {6, 7, 8}, 0}, {"standing", {0, 3, 6}, 1}, {"standing", {2, 5, 8}, 1},
                    {"lying", {3, 4, 5}, 2}, {"standing", {1, 4, 7}, 3}};
        if (places == 2)
            return {{"", {0, 1}, 0}, {"", {2, 5}, 0}, {"", {8, 7}, 0}, {"", {6, 3}, 0}, {"", {1, 2}, 0}, {"", {5, 8}, 0},
                    {"", {7, 6}, 0}, {"", {3, 0}, 0}, {"", {1, 4}, 1}, {"", {5, 4}, 1}, {"", {7, 4}, 1}, {"", {3, 4}, 1}};
        if (places == 1)
            return {{"", {0}, 0}, {"", {2}, 0}, {"", {8}, 0}, {"", {6}, 0}, {"", {1}, 0}, {"", {5}, 0}, {"", {7}, 0}, {"", {3}, 0},
                    {"", {MIDDLE}, 1}};
        return {};
    }
    double place_size() const override { return 2.0 / SMALL; }
    std::vector<Point> place_points() const override {
        std::vector<Point> found;
        for (int row = 0; row < SIDE; ++row)
            for (int col = 0; col < SIDE; ++col) found.push_back({(col - 1) * place_size(), (row - 1) * place_size()});
        return found;
    }

    std::vector<Point> samples() const override {
        std::vector<Point> found;
        for (const double y : spread(4))
            for (const double x : spread(4)) found.push_back({x, y});
        return found;
    }

protected:
    const Ways& ways() const override {
        if (fine_ == 1) {
            static const Ways whole = worked_out(*this, {{1, 0}, {0, -1}, {-1, 0}, {0, 1}}, 0.5, false);
            return whole;
        }
        static const Ways small = worked_out(*this, {{1, 0}, {0, -1}, {-1, 0}, {0, 1}}, 0.5, false, unit_);
        return small;
    }

    std::span<const Cell> steps_of(int) const override {
        static constexpr Cell STEPS[] = {{0, 1}, {-1, 0}, {0, -1}, {1, 0}};
        return STEPS;
    }

    std::span<const Cell> around_steps(int) const override {
        static constexpr Cell STEPS[] = {{0, 1}, {-1, 0}, {0, -1}, {1, 0}, {-1, 1}, {-1, -1}, {1, -1}, {1, 1}};
        return STEPS;
    }

    // Ring by ring, the nearer first in each: a reach is a disc, as nearly as squares make one.
    std::vector<Near> find_within(Cell cell, int steps) const override {
        struct Found {
            int ring, apart, row, col;
            auto operator<=>(const Found&) const = default;
        };
        std::vector<Found> all;
        for (int down = -steps; down <= steps; ++down)
            for (int across = -steps; across <= steps; ++across)
                if (ring(down, across) <= steps && contains({cell.row + down, cell.col + across}))
                    all.push_back({ring(down, across), down * down + across * across, cell.row + down, cell.col + across});
        std::sort(all.begin(), all.end());
        std::vector<Near> found;
        for (const Found& one : all) found.push_back({{one.row, one.col}, one.ring});
        return found;
    }

private:
    // The middle of a cell lies half a cell in from its corner; a small square's lies on the corner its numbers give.
    double shift() const { return fine_ > 1 ? 0.0 : 0.5; }

    int fine_;
    double unit_;
    mutable std::mutex made_;
    mutable std::shared_ptr<const Grid> finer_;

    // How far apart the middles of two cells are, so many rows and columns from each other, to the nearest whole cell.
    static int ring(int down, int across) {
        const int twice = 4 * (down * down + across * across);
        int found = 0;
        while ((2 * found + 1) * (2 * found + 1) <= twice) ++found;
        return found;
    }
};

}  // namespace

std::shared_ptr<const Grid> Grid::made(const Value& start) {
    const std::string& kind = start["kind"].text();
    const int rows = static_cast<int>(start["rows"].integer()), cols = static_cast<int>(start["cols"].integer());
    const double km = start["km_per_cell"].real();
    if (kind == "hex") return std::make_shared<HexGrid>(rows, cols, km);
    if (kind == "square") return std::make_shared<SquareGrid>(rows, cols, km);
    throw Wrong("There is no grid of kind " + kind);
}

std::shared_ptr<const Grid> Grid::covering(std::string_view kind, double width_km, double height_km, double km_per_cell) {
    const double width = width_km / km_per_cell, height = height_km / km_per_cell;
    if (kind == "hex") return HexGrid::covering(width, height, km_per_cell);
    if (kind == "square") return SquareGrid::covering(width, height, km_per_cell);
    throw Wrong("There is no grid of kind " + std::string(kind));
}

Value Grid::start() const {
    return Dict{{"kind", kind()}, {"rows", rows_}, {"cols", cols_}, {"km_per_cell", km_per_cell_}};
}

Grid::Ways Grid::worked_out(const Grid& grid, std::vector<Point> normals, double corner_share, bool only_upright,
                            double unit) {
    Ways found;
    const std::size_t edges = normals.size();
    for (std::size_t i = 0; i < edges; ++i) {
        const Point here = {normals[i].x * unit, normals[i].y * unit};
        const Point next = {normals[(i + 1) % edges].x * unit, normals[(i + 1) % edges].y * unit};
        const Point beyond = {here.x + next.x, here.y + next.y};
        found.steps.push_back(here);
        found.steps.push_back(beyond);
        found.points.push_back({here.x * 0.5, here.y * 0.5});
        found.points.push_back({beyond.x * corner_share, beyond.y * corner_share});
    }
    // On a hexagon track leaves through the edges and through the top and bottom corners alone.
    for (std::size_t point = 0; point < found.steps.size(); ++point)
        if (point % 2 == 0 || !only_upright || std::abs(found.steps[point].x) < 1e-9)
            found.ends.push_back(static_cast<int>(point));
    for (int odd = 0; odd < 2; ++odd) {
        const Cell from = {odd, 0};
        const Point middle = grid.centre(from);
        for (const Point& step : found.steps) {
            const Cell beyond = grid.cell_at(middle.x + step.x, middle.y + step.y);
            found.exits[static_cast<std::size_t>(odd)].push_back({beyond.row - from.row, beyond.col - from.col});
        }
    }
    found.normals = std::move(normals);
    return found;
}

std::vector<Cell> Grid::neighbours(Cell cell) const {
    std::vector<Cell> found;
    for (const Cell step : steps_of(cell.row)) {
        const Cell near = {cell.row + step.row, cell.col + step.col};
        if (contains(near)) found.push_back(near);
    }
    return found;
}

std::vector<Cell> Grid::around(Cell cell) const {
    std::vector<Cell> found;
    for (const Cell step : around_steps(cell.row)) {
        const Cell near = {cell.row + step.row, cell.col + step.col};
        if (contains(near)) found.push_back(near);
    }
    return found;
}

std::vector<Near> Grid::find_within(Cell cell, int steps) const {
    std::vector<Near> found = {{cell, 0}};
    std::unordered_set<Cell> reached = {cell};
    std::size_t from = 0;
    for (int step = 1; step <= steps; ++step) {
        const std::size_t to = found.size();
        for (; from < to; ++from)
            for (const Cell near : neighbours(found[from].cell))
                if (reached.insert(near).second) found.push_back({near, step});
    }
    return found;
}

std::vector<Near> Grid::within(Cell cell, int steps) const {
    const bool inside = steps <= cell.row && cell.row < rows_ - steps && steps <= cell.col && cell.col < cols_ - steps;
    if (!inside) return find_within(cell, steps);
    std::shared_ptr<const std::vector<Near>> around;
    {
        const std::lock_guard lock(kept_);
        auto& kept = around_[static_cast<std::size_t>(cell.row & 1)];
        if (kept.size() <= static_cast<std::size_t>(steps)) kept.resize(static_cast<std::size_t>(steps) + 1);
        if (kept[static_cast<std::size_t>(steps)] == nullptr) {
            auto offsets = std::make_shared<std::vector<Near>>(find_within(cell, steps));
            for (Near& one : *offsets) one.cell = {one.cell.row - cell.row, one.cell.col - cell.col};
            kept[static_cast<std::size_t>(steps)] = std::move(offsets);
        }
        around = kept[static_cast<std::size_t>(steps)];
    }
    std::vector<Near> found = *around;
    for (Near& one : found) one.cell = {one.cell.row + cell.row, one.cell.col + cell.col};
    return found;
}

std::vector<Near> Grid::within_any(std::span<const Cell> cells, int steps) const {
    if (cells.size() == 1) return within(cells.front(), steps);
    std::unordered_map<Cell, int> nearest;
    for (const Cell cell : cells)
        for (const Near& one : within(cell, steps)) {
            const auto [known, fresh] = nearest.try_emplace(one.cell, one.away);
            if (!fresh) known->second = std::min(known->second, one.away);
        }
    std::vector<Near> found;
    for (const auto& [cell, away] : nearest) found.push_back({cell, away});
    std::sort(found.begin(), found.end(), [](const Near& a, const Near& b) {
        return a.away != b.away ? a.away < b.away : a.cell < b.cell;
    });
    return found;
}

std::vector<Near> Grid::steps_around(bool odd_row, int steps) const {
    const int middle = 2 * steps + 2, across = 2 * middle + 2;
    const auto roomy = made(Dict{{"kind", kind()}, {"rows", across}, {"cols", across}, {"km_per_cell", km_per_cell_}});
    const Cell from = {middle + odd_row, middle};
    std::vector<Near> found = roomy->within(from, steps);
    for (Near& one : found) one.cell = {one.cell.row - from.row, one.cell.col - from.col};
    return found;
}

bool Grid::is_track_end(int point) const {
    const std::vector<int>& ends = track_ends();
    return std::find(ends.begin(), ends.end(), point) != ends.end();
}

Exit Grid::track_exit(Cell cell, int point) const {
    const Cell step = ways().exits[static_cast<std::size_t>(cell.row & 1)][static_cast<std::size_t>(point)];
    return {{cell.row + step.row, cell.col + step.col}, opposite(point)};
}

std::vector<Cell> Grid::track_flanks(Cell cell, int point) const {
    if (point % 2 == 0) return {};
    const int count = track_point_count();
    return {track_exit(cell, point - 1).cell, track_exit(cell, (point + 1) % count).cell};
}

// In the steps numpy takes, so that of two ways turning as much the same one comes out first.
double Grid::track_turn(int start, int end) const {
    const Point in = track_points()[static_cast<std::size_t>(start)], out = track_points()[static_cast<std::size_t>(end)];
    const double from = std::sqrt(in.x * in.x + in.y * in.y), to = std::sqrt(out.x * out.x + out.y * out.y);
    const double along = -in.x / from * (out.x / to) + -in.y / from * (out.y / to);
    return std::acos(std::clamp(along, -1.0, 1.0)) * (180 / std::numbers::pi);
}

}  // namespace rail
