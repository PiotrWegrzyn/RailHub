// How many buildings of each kind stand in each cell and what they give the cells around them, kept up as they come
// and go (the counts and sums of railroads.sim.growth). Everything goes by the number of a cell on the map.
#pragma once

#include <cstdint>
#include <vector>

#include "../constructions.hpp"
#include "../money/by.hpp"
#include "lines.hpp"

namespace rail {

class Census {
public:
    explicit Census(const Land& land);

    void clear();
    void add(int flat, BuildingKind kind, int many);

    int in(int flat, BuildingKind kind) const {
        const std::vector<std::int16_t>& held = counts_[kind];
        return held.empty() ? 0 : held[static_cast<std::size_t>(flat)];
    }
    int in(Cell cell, BuildingKind kind) const { return in(grid_.flat(cell), kind); }
    int standing(BuildingKind kind) const { return standing_[kind]; }
    int buildings(int flat) const { return occupied_[static_cast<std::size_t>(flat)]; }
    std::vector<int> cells_with(BuildingKind kind) const { return cells_[kind]; }  // in order

    // The points in a cell and those up to NEIGHBOURHOOD_STEPS away, and in it and those beside it only, by row
    // (point_rows).
    int nearby(Points points, int flat) const { return whole_[static_cast<std::size_t>(points)][static_cast<std::size_t>(flat)]; }
    int nearby(Points points, Cell cell) const { return nearby(points, grid_.flat(cell)); }
    int whole(int row, int flat) const { return whole_[static_cast<std::size_t>(row)][static_cast<std::size_t>(flat)]; }
    int close(int row, int flat) const { return close_[static_cast<std::size_t>(row)][static_cast<std::size_t>(flat)]; }
    int population() const;

    // The cells beside one, -1 off the map, always so many; and the numbers of those up to NEIGHBOURHOOD_STEPS away,
    // itself first, the nearest first.
    int sides() const { return sides_; }
    const int* beside(int flat) const { return &beside_[static_cast<std::size_t>(flat * sides_)]; }
    struct Around {
        const int* first;
        const int* close_end;  // past those beside it
        const int* last;
        const int* begin() const { return first; }
        const int* end() const { return last; }
    };
    Around around(int flat) const;

private:
    const Grid& grid_;
    int sides_ = 0;
    std::vector<int> beside_, around_, starts_, closes_;
    By<BuildingKind, std::vector<std::int16_t>> counts_;
    By<BuildingKind, std::vector<int>> cells_;
    By<BuildingKind, int> standing_;
    std::vector<int> occupied_;
    std::vector<std::vector<int>> whole_, close_;
};

}  // namespace rail
