// Where the roads of towns run (railroads.ui.pixel.town_roads): all round every cell a building of a town or
// an engine shed stands in, but along water, and from each loose piece of road to the nearest other by the
// shortest way round the cells.
#pragma once

#include <cstdint>
#include <vector>

#include "hexes.hpp"

namespace rail::streets {

// What a road is surfaced with, by how many people live round it.
enum Surface : std::int8_t { NO_ROAD = -1, DIRT, SETTS, STREET, ASPHALT };
constexpr int SURFACES = 4;

class Roads {
public:
    explicit Roads(const Hexes& hexes);

    // Lays them, given which cells are land and those of them with a road all round but along water.
    void lay(const std::vector<char>& land, const std::vector<int>& roaded);

    // Every edge with a road, and whether one is among them.
    const std::vector<int>& all() const { return all_; }
    bool runs(int edge) const { return edge != NONE && runs_[static_cast<std::size_t>(edge)] != 0; }

private:
    struct Came {
        int corner = NONE, edge = NONE;
    };

    void add(int edge);
    int piece_of(int corner);
    void join(const std::vector<int>& piece, const std::vector<char>& land);

    const Hexes& hexes_;
    std::vector<int> all_;
    std::vector<char> runs_;
    // For each corner of a piece of road another of it, nearer to the one that stands for the whole piece.
    std::vector<int> nearer_;
    // How the search for the nearest other piece came to each corner, and in which search.
    std::vector<Came> came_;
    std::vector<int> seen_;
    int search_ = 0;
};

}  // namespace rail::streets
