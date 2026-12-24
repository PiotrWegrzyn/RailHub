#include "area.hpp"

#include <algorithm>
#include <cmath>

#include "../tables.hpp"

namespace rail::places {

namespace {

// What of a ring lies on one side of a line, x or y at a bound.
std::vector<Point> cut(const std::vector<Point>& ring, double Point::* axis, double bound, bool keep_above) {
    const auto kept = [&](Point point) { return keep_above ? point.*axis >= bound : point.*axis <= bound; };
    std::vector<Point> found;
    for (std::size_t i = 0; i < ring.size(); ++i) {
        const Point here = ring[i], before = ring[(i + ring.size() - 1) % ring.size()];
        if (kept(here) != kept(before)) {
            const double part = (bound - before.*axis) / (here.*axis - before.*axis);
            found.push_back({before.x + part * (here.x - before.x), before.y + part * (here.y - before.y)});
        }
        if (kept(here)) found.push_back(here);
    }
    return found;
}

// The least and the most x and y of these points.
struct Box {
    explicit Box(const std::vector<Point>& points) {
        for (const Point& one : points) {
            least = {std::min(least.x, one.x), std::min(least.y, one.y)};
            most = {std::max(most.x, one.x), std::max(most.y, one.y)};
        }
    }
    bool meets(Point from, Point to) const { return most.x >= from.x && least.x <= to.x && most.y >= from.y && least.y <= to.y; }
    bool is_inside(Point from, Point to) const { return least.x >= from.x && most.x <= to.x && least.y >= from.y && most.y <= to.y; }

    Point least = {INFINITY, INFINITY}, most = {-INFINITY, -INFINITY};
};

}  // namespace

double numpy_sum(const double* first, std::size_t count) {
    constexpr std::size_t SIDE_BY_SIDE = 8, MOST = 128;
    if (count > MOST) {
        const std::size_t half = count / 2 - count / 2 % SIDE_BY_SIDE;
        return numpy_sum(first, half) + numpy_sum(first + half, count - half);
    }
    double sum = 0.0;
    std::size_t at = 0;
    if (count >= SIDE_BY_SIDE) {
        double sums[SIDE_BY_SIDE] = {};
        for (; at + SIDE_BY_SIDE <= count; at += SIDE_BY_SIDE)
            for (std::size_t i = 0; i < SIDE_BY_SIDE; ++i) sums[i] += first[at + i];
        sum = ((sums[0] + sums[1]) + (sums[2] + sums[3])) + ((sums[4] + sums[5]) + (sums[6] + sums[7]));
    }
    for (; at < count; ++at) sum += first[at];
    return sum;
}

Area::Area(const Bounds& bounds, const Grid& grid) : bounds_(bounds), grid_(grid) {
    std::vector<Line> in_cell;
    for (const Point& point : grid.samples()) {
        if (in_cell.empty() || in_cell.back().y != point.y) in_cell.push_back({point.y, 0, in_a_cell_, {}});
        in_cell.back().across.push_back(point.x);
        ++in_a_cell_;
    }
    for (int row = 0; row < grid.rows(); ++row)
        for (Line line : in_cell) {
            line.y = grid.centre({row, 0}).y + line.y;
            line.row = row;
            lines_.push_back(std::move(line));
        }
    std::ranges::stable_sort(lines_, {}, &Line::y);
}

Point Area::on_plane(Degrees at) const {
    const Point km = bounds_.to_km(at);
    return {km.x / grid_.km_per_cell(), km.y / grid_.km_per_cell()};
}

Degrees Area::in_world(Point at) const { return bounds_.to_degrees({at.x * grid_.km_per_cell(), at.y * grid_.km_per_cell()}); }

std::vector<Point> Area::projected(const std::vector<Degrees>& line) const {
    std::vector<Point> found;
    found.reserve(line.size());
    for (const Degrees at : line) found.push_back(on_plane(at));
    return found;
}

// An ocean shrinks to the few edges that matter.
std::vector<Point> Area::clipped(std::vector<Point> ring) const {
    const Box box(ring);
    if (!box.meets(least(), most())) return {};
    if (box.is_inside(least(), most())) return ring;
    for (double Point::* axis : {&Point::x, &Point::y}) {
        ring = cut(ring, axis, least().*axis, true);
        ring = cut(ring, axis, most().*axis, false);
    }
    return ring;
}

Marks Area::covered(const std::vector<Shape>& polygons, double share) const {
    if (polygons.empty()) return Marks(static_cast<std::size_t>(grid_.count()), 0);
    std::vector<std::uint8_t> inside(static_cast<std::size_t>(grid_.count()) * in_a_cell_, 0);
    std::vector<std::vector<double>> crossings(lines_.size());
    for (const Shape& polygon : polygons) {
        std::size_t first = lines_.size(), last = 0;
        for (const std::vector<Degrees>& part : polygon.parts) {
            const std::vector<Point> ring = clipped(projected(part));
            if (ring.size() < 3) continue;
            for (std::size_t i = 0; i < ring.size(); ++i) {
                const Point from = ring[i], to = ring[(i + 1) % ring.size()];
                const auto from_line = std::ranges::lower_bound(lines_, std::min(from.y, to.y), {}, &Line::y) - lines_.begin();
                for (auto at = static_cast<std::size_t>(from_line); at < lines_.size() && lines_[at].y < std::max(from.y, to.y); ++at) {
                    crossings[at].push_back(from.x + (lines_[at].y - from.y) * (to.x - from.x) / (to.y - from.y));
                    first = std::min(first, at);
                    last = std::max(last, at + 1);
                }
            }
        }
        // A point lies inside if the outline is crossed an odd number of times on the way to it.
        for (std::size_t at = first; at < last; ++at) {
            std::vector<double>& xs = crossings[at];
            std::ranges::sort(xs);
            const Line& line = lines_[at];
            for (int col = 0; !xs.empty() && col < grid_.cols(); ++col) {
                const Cell cell = {line.row, col};
                const double middle = grid_.centre(cell).x;
                std::uint8_t* points = &inside[static_cast<std::size_t>(grid_.flat(cell)) * in_a_cell_ + line.first];
                for (const double across : line.across) {
                    const auto crossed = std::ranges::lower_bound(xs, middle + across) - xs.begin();
                    *points++ |= static_cast<std::uint8_t>(crossed & 1);
                }
            }
            xs.clear();
        }
    }
    Marks found;
    for (auto from = inside.begin(); from != inside.end(); from += static_cast<std::ptrdiff_t>(in_a_cell_)) {
        const auto held = std::count(from, from + static_cast<std::ptrdiff_t>(in_a_cell_), 1);
        found.push_back(static_cast<double>(held) / static_cast<double>(in_a_cell_) >= share);
    }
    return found;
}

std::vector<Point> Area::along(const std::vector<Degrees>& line) const {
    static const double STEP = table("area", "LINE_STEP").real();
    const std::vector<Point> corners = projected(line);
    std::vector<Point> found;
    if (!Box(corners).meets(least(), most())) return found;
    for (std::size_t i = 0; i + 1 < corners.size(); ++i) {
        const Point from = corners[i], to = corners[i + 1];
        const double x = to.x - from.x, y = to.y - from.y;
        const double count = std::max(1.0, std::ceil(std::hypot(x, y) / STEP));
        for (int k = 0; k < static_cast<int>(count); ++k) found.push_back({from.x + x / count * k, from.y + y / count * k});
    }
    found.push_back(corners.back());
    return found;
}

double Area::length_km(const std::vector<const Shape*>& lines, double margin_km) const {
    const double margin = margin_km / grid_.km_per_cell();
    const Point most = {grid_.size().x + margin, grid_.size().y + margin};
    const auto is_near = [&](Point at) { return at.x >= -margin && at.y >= -margin && at.x <= most.x && at.y <= most.y; };
    double total = 0.0;
    for (const Shape* shape : lines)
        for (const std::vector<Degrees>& part : shape->parts) {
            const std::vector<Point> points = projected(part);
            std::vector<double> steps;
            for (std::size_t i = 0; i + 1 < points.size(); ++i)
                if (is_near(points[i]) && is_near(points[i + 1]))
                    steps.push_back(std::hypot(points[i + 1].x - points[i].x, points[i + 1].y - points[i].y));
            total += numpy_sum(steps.data(), steps.size());
        }
    return total * grid_.km_per_cell();
}

}  // namespace rail::places
