// The sides and corners of a map's hexagons by number: a side two cells share is one road whichever of them
// it is asked of, and a corner is the same for all the cells round it. Side k of a cell faces 60 k degrees round
// from east through south, and runs from its corner k to its corner k + 1.
#pragma once

#include <array>
#include <cmath>
#include <vector>

#include "../grid.hpp"

namespace rail::streets {

constexpr int SIDES = 6;
constexpr int NONE = -1;
// How far a cell's corner is from its middle, in cells.
inline const double HEX_RADIUS = 1 / std::sqrt(3.0);

class Hexes {
public:
    explicit Hexes(const Grid& grid);

    int cells() const { return rows_ * cols_; }
    Cell cell(int number) const { return {number / cols_, number % cols_}; }
    int edges() const { return cells() * 3; }
    int corners() const { return static_cast<int>(meeting_.size()); }

    // The cell across a side, NONE off the map.
    int beside(int cell, int side) const { return beside_[static_cast<std::size_t>(cell * SIDES + side)]; }
    // The side a cell shares with the one across it, NONE where that is off the map.
    int edge(int cell, int side) const {
        const int other = beside(cell, side);
        return other == NONE ? NONE : side < 3 ? cell * 3 + side : other * 3 + side - 3;
    }
    // The first of the two cells an edge lies between, by row and then by column, which way it faces from there,
    // and the second of them.
    static int first_of(int edge) { return edge / 3; }
    static int side_of(int edge) { return edge % 3; }
    int second_of(int edge) const { return beside(edge / 3, edge % 3); }
    // The third side meeting side k and side k + 1 of a cell at the corner between them.
    int away(int cell, int side) const {
        const int one = beside(cell, side), other = beside(cell, (side + 1) % SIDES);
        return one == NONE || other == NONE ? NONE : edge(one, (side + 2) % SIDES);
    }

    int corner(int cell, int corner) const;
    // From a corner along each of the three edges meeting there, in the order the Python game looks: the edge, NONE
    // where no two cells of the map share it, and the corner at its other end.
    int edge_from(int corner, int way) const {
        return meeting_[static_cast<std::size_t>(corner)][static_cast<std::size_t>(way)];
    }
    int corner_from(int corner, int way) const;
    // Where a corner lies, in half cells across and half radii down: whole numbers, which the picks along
    // roads go by.
    struct Key {
        int x = 0, y = 0;
        auto operator<=>(const Key&) const = default;
    };
    Key key(int corner) const { return {corner % across_, corner / across_ / 2 * 3 + corner / across_ % 2}; }
    static Point point(Key key) { return {key.x / 2.0, key.y * HEX_RADIUS / 2}; }
    // Some corners put in the order of their keys, from the west and there from the north on.
    void sort(std::vector<int>& corners) const;

private:
    int numbered(Key key) const { return (key.y / 3 * 2 + key.y % 3) * across_ + key.x; }

    int rows_, cols_, across_;  // how many corners lie across the map
    std::vector<int> beside_;
    std::vector<std::array<int, 3>> meeting_;
};

}  // namespace rail::streets
