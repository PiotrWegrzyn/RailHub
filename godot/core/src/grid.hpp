// How a map is divided into cells: hexagons with a point at the top, or squares. Only this file knows
// how many sides a cell has; everything else asks for neighbours, cells around, the ways track runs
// and where a cell lies.
//
// Positions are in cell units: x to the east, y to the south, centres of neighbouring cells one unit
// apart, so units times km_per_cell are the map's kilometres and units times 73 the model's metres.
#pragma once

#include <array>
#include <memory>
#include <mutex>
#include <set>
#include <span>
#include <string>
#include <string_view>
#include <vector>

#include "value.hpp"

namespace rail {

struct Point {
    double x = 0.0;
    double y = 0.0;
};

// A cell and how many steps away it is, from cell to neighbouring cell.
struct Near {
    Cell cell;
    int away = 0;
};

// Where track leaving a cell goes on: the cell it runs into and the track point it comes in by.
struct Exit {
    Cell cell;
    int point = 0;
};

class Grid {
public:
    virtual ~Grid() = default;
    static std::shared_ptr<const Grid> made(const Value& start);
    // The one of a kind that covers so many kilometres best.
    static std::shared_ptr<const Grid> covering(std::string_view kind, double width_km, double height_km, double km_per_cell);
    Value start() const;

    virtual std::string_view kind() const = 0;
    int rows() const { return rows_; }
    int cols() const { return cols_; }
    double km_per_cell() const { return km_per_cell_; }

    int count() const { return rows_ * cols_; }
    int flat(Cell cell) const { return cell.row * cols_ + cell.col; }
    Cell cell(int flat) const { return {flat / cols_, flat % cols_}; }
    bool contains(Cell cell) const {
        return cell.row >= 0 && cell.row < rows_ && cell.col >= 0 && cell.col < cols_;
    }

    virtual Point size() const = 0;
    virtual Point centre(Cell cell) const = 0;
    virtual double row_step() const = 0;  // how far the middles of a row lie south of those of the row above
    // The cell under a point; it can lie outside the map.
    virtual Cell cell_at(double x, double y) const = 0;
    virtual std::vector<Point> corners(Cell cell) const = 0;
    // Points spread evenly over a cell, from its centre, row by row: how much of it something covers.
    virtual std::vector<Point> samples() const = 0;

    // The cells sharing an edge with this one, always in the same order.
    std::vector<Cell> neighbours(Cell cell) const;
    // The cells next to this one as the rules count them, one step away: those sharing an edge, and on squares
    // those sharing only a corner too.
    std::vector<Cell> around(Cell cell) const;
    int around_count() const { return static_cast<int>(around_steps(0).size()); }
    // How many steps apart two cells are: from cell to neighbouring cell on hexagons, and on squares how far apart
    // their middles are, to the nearest whole cell.
    virtual int steps_between(Cell one, Cell other) const = 0;
    // Every cell at most `steps` steps away, itself first, then ring by ring: goods are handed out
    // in this order.
    std::vector<Near> within(Cell cell, int steps) const;
    // The same around several cells, each as far as from the nearest of them: a station with more
    // platforms.
    std::vector<Near> within_any(std::span<const Cell> cells, int steps) const;
    // The steps from a cell on an even row, or on an odd one, to every cell at most so many away: rows
    // down and columns across, in the order of `within` clear of the map's edges.
    std::vector<Near> steps_around(bool odd_row, int steps) const;

    // How many places for buildings a cell is divided into: the six sixths of a hexagon, each facing an edge, or three
    // rows of three in a square, numbered row by row from the north-west one.
    virtual int places() const = 0;
    // The places track leaving a cell by these track points runs through, in order; none on a hexagon, whose track
    // runs past its sixths.
    virtual std::vector<int> places_under(const std::set<int>& points) const = 0;
    // How many places all the track of a cell takes, by its widest piece and the track points it leaves by.
    virtual int track_places(int tracks, const std::set<int>& points) const = 0;
    // Runs of places a building taking so many of them may stand on, each with the way it lies there: "lying" or
    // "standing" for one taking half a hexagon or a row of a square, else "". The runs of a lower rank are better, and
    // those of one rank as good as each other.
    struct Run {
        std::string layout;
        std::vector<int> places;
        int rank = 0;
    };
    virtual std::vector<Run> runs_of(int places) const = 0;
    // The middle of each place from the cell's middle, and how far across a place is.
    virtual std::vector<Point> place_points() const = 0;
    virtual double place_size() const = 0;

    // The grid track is laid on where that is not this one: on squares one of small squares, so many to a cell's
    // side, of which the first of every cell lies across its western and northern edge, under the street there, and
    // the six after it across its block, two to a place. Positions on it are in the cells of this grid.
    virtual std::shared_ptr<const Grid> finer() const { return nullptr; }
    // How many cells of this grid go into the side of a cell of the map: more than one on such a finer grid.
    virtual int fine() const { return 1; }
    // On a finer grid: the cell of the map a small square belongs to, and which of that cell's places it is part of,
    // or -1 on a street. On any other grid the cell itself, part of no place.
    virtual Cell home(Cell cell) const { return cell; }
    virtual int place_of(Cell) const { return -1; }

    // One unit vector for each edge, straight across it to the neighbour's centre.
    const std::vector<Point>& edge_normals() const { return ways().normals; }

    // Track runs between track points, which go round a cell from the middle of the first edge, the
    // middle of an edge and a corner in turn: twelve on a hexagon, eight on a square.
    int track_point_count() const { return static_cast<int>(ways().steps.size()); }
    // From a cell's centre to the centre of the cell beyond each track point, and to the point.
    const std::vector<Point>& track_steps() const { return ways().steps; }
    const std::vector<Point>& track_points() const { return ways().points; }
    // The track points track may leave a cell by.
    const std::vector<int>& track_ends() const { return ways().ends; }
    bool is_track_end(int point) const;
    int opposite(int point) const { return (point + track_point_count() / 2) % track_point_count(); }
    Exit track_exit(Cell cell, int point) const;
    // The two cells track through a corner runs between; none at the middle of an edge.
    std::vector<Cell> track_flanks(Cell cell, int point) const;
    // How many degrees track bends between two of its points.
    double track_turn(int start, int end) const;

protected:
    Grid(int rows, int cols, double km_per_cell) : rows_(rows), cols_(cols), km_per_cell_(km_per_cell) {}

    struct Ways {
        std::vector<Point> normals, steps, points;
        std::vector<int> ends;
        // Rows down and columns across to the cell beyond each track point, for even and odd rows.
        std::array<std::vector<Cell>, 2> exits;
    };
    virtual const Ways& ways() const = 0;
    // Steps to the neighbours of a cell on an even row and on an odd one, and to the cells around it.
    virtual std::span<const Cell> steps_of(int row) const = 0;
    virtual std::span<const Cell> around_steps(int row) const { return steps_of(row); }
    virtual std::vector<Near> find_within(Cell cell, int steps) const;
    // `unit` is how far apart the middles of neighbouring cells lie.
    static Ways worked_out(const Grid& grid, std::vector<Point> normals, double corner_share, bool only_upright,
                           double unit = 1.0);

    int rows_;
    int cols_;
    double km_per_cell_;

private:
    mutable std::mutex kept_;
    // The cells around a cell clear of the map's edges, as rows down and columns across.
    mutable std::array<std::vector<std::shared_ptr<const std::vector<Near>>>, 2> around_;
};

}  // namespace rail
