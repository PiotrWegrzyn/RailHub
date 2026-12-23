// What the sixths of town cells are filled with (railroads.ui.pixel.town_fillers): gardens where few live,
// parks, squares and markets where more do, and the same ground under the buildings between them.
#pragma once

#include <cstdint>
#include <vector>

#include "../constructions.hpp"
#include "hexes.hpp"
#include "layouts.hpp"

namespace rail::streets {

// What stands in a cell, as far as its town goes.
struct Standings {
    int people = 0;
    int used = 0;                // how much of its room is taken
    bool built = false;          // a building of a town stands there, one that does not grow from the land
    bool annex = false;          // a facility stands there
    bool railway = false;        // track or a station runs through it
    std::uint8_t taken = 0;      // in a town's cell a bit for each sixth something stands on
    std::uint8_t on_ground = 0;  // and for each on the ground of the town round it
    std::uint64_t contents = 0;  // another number for whatever else stands there, nought for nothing

    bool roaded() const { return built || annex; }  // a road runs all round it
};
Standings standings_of(const Constructions& built, const Land& land, Cell cell);

class Town {
public:
    explicit Town(const Hexes& hexes);

    // Works everything out from what stands in each cell. Minor rivers run by `stream` (Land::stream).
    void fill(const std::vector<Standings>& standing, const std::vector<int>& cells, const std::vector<std::uint8_t>& stream);

    // How many people live and work in a cell and the six round it.
    int crowd(int cell) const { return crowd_[static_cast<std::size_t>(cell)]; }
    const Sixths& sixths(int cell) const { return sixths_[static_cast<std::size_t>(cell)]; }

private:
    void spread(std::vector<int>& into, int cell, int amount) const;

    const Hexes& hexes_;
    std::vector<int> crowd_, built_;
    std::vector<Sixths> sixths_;
};

}  // namespace rail::streets
