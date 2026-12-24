// The part of the world being made into a map, and how shapes are measured against its cells
// (railroads.mapgen.area).
#pragma once

#include <cstdint>
#include <vector>

#include "../grid.hpp"
#include "world.hpp"

namespace rail::places {

// A yes or no for each cell of a map, or a bit for each edge of it.
using Marks = std::vector<std::uint8_t>;

class Area {
public:
    Area(const Bounds& bounds, const Grid& grid);

    const Grid& grid() const { return grid_; }
    Point on_plane(Degrees at) const;
    Degrees in_world(Point at) const;

    // The points cells are measured by, a line of them across all cells of a row at a time.
    struct Line {
        double y = 0.0;
        int row = 0;
        std::size_t first = 0;       // its first point among those of a cell
        std::vector<double> across;  // where its points lie in a cell, from the middle of it
    };
    const std::vector<Line>& lines() const { return lines_; }  // from north to south
    std::size_t points_in_a_cell() const { return in_a_cell_; }

    // The cells of which at least this share lies inside any of the polygons.
    Marks covered(const std::vector<Shape>& polygons, double share) const;
    // Points along a line of the world, so close to each other that they miss no cell; none if it lies off the map.
    std::vector<Point> along(const std::vector<Degrees>& line) const;
    // How far lines run on the map and so many kilometres round it.
    double length_km(const std::vector<const Shape*>& lines, double margin_km) const;

private:
    std::vector<Point> projected(const std::vector<Degrees>& line) const;
    std::vector<Point> clipped(std::vector<Point> ring) const;
    // A cell round the map each way: what lies outside doesn't matter to it.
    Point least() const { return {-1, -1}; }
    Point most() const { return {grid_.size().x + 1, grid_.size().y + 1}; }

    Bounds bounds_;
    const Grid& grid_;
    std::vector<Line> lines_;
    std::size_t in_a_cell_ = 0;
};

// Added up in the order numpy adds, which decides the last digits.
double numpy_sum(const double* first, std::size_t count);

}  // namespace rail::places
