#include "land_drawn.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <memory>

namespace rail {

namespace {

constexpr std::size_t MATES = 3;  // the most cells a corner of a cell can share with it

// For each corner of a cell the steps to the others sharing it, and for each edge, from each corner to the
// next, the step to the cell across it: the same for every cell of the even rows and of the odd ones.
struct Around {
    std::vector<std::vector<Cell>> corners;
    std::vector<Cell> edges;
};

Around around(const Grid& grid, int odd) {
    constexpr int ACROSS = 8, NEAR = 2;
    const auto roomy = Grid::made(Dict{{"kind", grid.kind()}, {"rows", ACROSS}, {"cols", ACROSS}, {"km_per_cell", grid.km_per_cell()}});
    const Cell from = {ACROSS / 2 + odd, ACROSS / 2};
    const Point middle = roomy->centre(from);
    const std::vector<Point> corners = roomy->corners(from);
    std::vector<Cell> near;
    for (const Near& one : roomy->within(from, NEAR))
        if (one.away > 0) near.push_back(one.cell);
    std::sort(near.begin(), near.end());
    Around found;
    for (std::size_t k = 0; k < corners.size(); ++k) {
        const Point &here = corners[k], &next = corners[(k + 1) % corners.size()];
        std::vector<Cell>& mates = found.corners.emplace_back();
        for (const Cell cell : near) {
            const std::vector<Point> theirs = roomy->corners(cell);
            if (std::any_of(theirs.begin(), theirs.end(), [&](const Point& one) { return std::hypot(one.x - here.x, one.y - here.y) < 0.01; }))
                mates.push_back({cell.row - from.row, cell.col - from.col});
        }
        const Cell across = roomy->cell_at(here.x + next.x - middle.x, here.y + next.y - middle.y);
        found.edges.push_back({across.row - from.row, across.col - from.col});
    }
    return found;
}

Floats flat(const std::vector<Point>& points, Point from) {
    Floats found;
    for (const Point& one : points) {
        found.push_back(static_cast<float>(one.x - from.x));
        found.push_back(static_cast<float>(one.y - from.y));
    }
    return found;
}

}  // namespace

Dict drawn(const Land& land, Point origin) {
    const Grid& grid = land.grid();
    const std::array<Around, 2> around_rows = {around(grid, 0), around(grid, 1)};
    const std::size_t sides = around_rows[0].edges.size(), cells = static_cast<std::size_t>(grid.count());
    Floats centres;
    Ints corner_mates, edge_mates;  // -1 for none
    centres.reserve(cells * 2);
    corner_mates.reserve(cells * sides * MATES);
    edge_mates.reserve(cells * sides);
    for (int i = 0; i < grid.count(); ++i) {
        const Cell cell = grid.cell(i);
        const Point at = grid.centre(cell);
        centres.push_back(static_cast<float>(at.x - origin.x));
        centres.push_back(static_cast<float>(at.y - origin.y));
        const Around& here = around_rows[static_cast<std::size_t>(cell.row & 1)];
        const auto number = [&](Cell step) {
            const Cell there = {cell.row + step.row, cell.col + step.col};
            return grid.contains(there) ? grid.flat(there) : -1;
        };
        for (const std::vector<Cell>& steps : here.corners) {
            std::size_t mates = 0;
            for (const Cell step : steps)
                if (const int mate = number(step); mate >= 0 && mates < MATES) {
                    corner_mates.push_back(mate);
                    ++mates;
                }
            for (; mates < MATES; ++mates) corner_mates.push_back(-1);
        }
        for (const Cell step : here.edges) edge_mates.push_back(number(step));
    }
    const Cell any = {0, 0};
    Dict found = land.start().dict();
    found.set("size", List{grid.size().x, grid.size().y});
    found.set("centres", std::move(centres));
    found.set("corners", flat(grid.corners(any), grid.centre(any)));
    found.set("corner_mates", std::move(corner_mates));
    found.set("edge_mates", std::move(edge_mates));
    found.set("edge_normals", flat(grid.edge_normals(), {}));
    found.set("track_points", flat(grid.track_points(), {}));
    found.set("track_steps", flat(grid.track_steps(), {}));
    found.set("track_ends", listed(grid.track_ends(), [](int one) { return one; }));
    // On squares the railway lies on small squares, so many to a cell's side: the middle of small square (row, col)
    // lies col / fine and row / fine cells from the map's corner.
    if (const int fine = land.rails().grid().fine(); fine > 1) found.set("fine", fine);
    return found;
}

}  // namespace rail
