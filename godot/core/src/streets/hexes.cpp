#include "hexes.hpp"

#include <algorithm>

namespace rail::streets {

namespace {

// From a cell's middle to its corners, as Hexes::Key counts.
constexpr std::array<Hexes::Key, SIDES> CORNERS = {{{1, -1}, {1, 1}, {0, 2}, {-1, 1}, {-1, -1}, {0, -2}}};
// From a corner to the three next to it: from the top corner of a cell up and to the two below either side of
// it, from a bottom corner down and to the two above.
constexpr std::array<std::array<Hexes::Key, 3>, 2> STEPS = {{{{{0, -2}, {1, 1}, {-1, 1}}}, {{{0, 2}, {1, -1}, {-1, -1}}}}};
// Which of those ways each of a cell's sides to the east and south is, from its first corner and from its second.
constexpr std::array<std::array<std::size_t, 2>, 3> WAYS = {{{0, 0}, {2, 1}, {2, 1}}};

}  // namespace

Hexes::Hexes(const Grid& grid) : rows_(grid.rows()), cols_(grid.cols()), across_(2 * grid.cols() + 2) {
    beside_.reserve(static_cast<std::size_t>(cells() * SIDES));
    for (int cell = 0; cell < cells(); ++cell)
        for (int side = 0; side < SIDES; ++side) {
            const Cell other = grid.track_exit(grid.cell(cell), 2 * side).cell;
            beside_.push_back(grid.contains(other) ? grid.flat(other) : NONE);
        }
    meeting_.assign(static_cast<std::size_t>(2 * (rows_ + 1) * across_), {NONE, NONE, NONE});
    for (int cell = 0; cell < cells(); ++cell)
        for (int side = 0; side < 3; ++side) {
            const auto& [there, back] = WAYS[static_cast<std::size_t>(side)];
            meeting_[static_cast<std::size_t>(corner(cell, side))][there] = edge(cell, side);
            meeting_[static_cast<std::size_t>(corner(cell, side + 1))][back] = edge(cell, side);
        }
}

int Hexes::corner(int cell, int corner) const {
    const int row = cell / cols_, col = cell % cols_;
    const Key step = CORNERS[static_cast<std::size_t>(corner % SIDES)];
    return numbered({2 * col + 1 + (row & 1) + step.x, 3 * row + 2 + step.y});
}

int Hexes::corner_from(int corner, int way) const {
    const Key here = key(corner);
    const Key step = STEPS[static_cast<std::size_t>(here.y % 3)][static_cast<std::size_t>(way)];
    return numbered({here.x + step.x, here.y + step.y});
}

void Hexes::sort(std::vector<int>& corners) const {
    const int down = 2 * (rows_ + 1);
    for (int& corner : corners) corner = corner % across_ * down + corner / across_;
    std::ranges::sort(corners);
    for (int& corner : corners) corner = corner % down * across_ + corner / down;
}

}  // namespace rail::streets
