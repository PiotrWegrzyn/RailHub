// What the plots of town cells are laid out like (railroads.ui.pixel.plot_layouts): gardens, squares,
// markets, parks and the banks of rivers, with the fences round them and between them. A layout is drawn up on
// one sixth of a cell, or on two side by side, in metres out from the cell's middle and across.
#pragma once

#include <array>
#include <cstdint>
#include <string>
#include <vector>

#include "../value.hpp"

namespace rail::streets {

// What a sixth of a town cell holds: ground alone, under a building or track, or a plot to be laid out.
enum class Filler : std::uint8_t { NONE, LAWN, SETTS, GARDEN, VEGETABLES, RIVERSIDE, PARK, SQUARE, MARKET };
constexpr std::size_t FILLERS = 9;
Filler filler_of(std::string_view name);
std::string_view name_of(Filler one);
inline bool is_plot(Filler one) { return one >= Filler::GARDEN; }
// The sixths of a cell by the sides they face.
using Sixths = std::array<Filler, 6>;

// The ground a sixth is laid with: the land's own, a mown lawn or paving.
enum class Floor : std::uint8_t { LAND, LAWN, PAVING };
Floor floor_of(Filler one);

struct Put {
    std::vector<std::string> what;  // one of these, picked by chance
    double out = 0.0, across = 0.0;
    int turn = -1;                  // in sixths of a turn from facing out, or -1 for any way by chance
    double often = 1.0;             // how often it is there
    double strays = 0.0;            // how far from its spot
    double down = 0.0;              // how much nearer the viewer than its spot, whichever way the sixth lies
    int like = -1;                  // those of a layout with the same number look alike
    int salt = 0;                   // a number for its choice, the same wherever that comes up
};

struct Layout {
    std::string name;
    std::array<double, FILLERS> often{};  // for each kind of plot, beside the others it may take
    int sixths = 1;
    int first_age = 0, last_age = 0;
    bool gate = false;    // the fence along its first sixth has one
    bool star = false;    // so grand that a cell takes one at most
    bool middle = false;  // lies in the very middle of its cell
    std::vector<Put> puts;

    bool in_age(int age) const { return first_age <= age && age <= last_age; }
};

struct Layouts {
    Layouts();

    std::vector<Layout> all;  // those of plots, then the fences along the road, then those between plots
    int fences = 0;           // the number of the first fence
    int partings = 0;         // and of the first parting
    int fence(const std::string& name) const;
    int parting(const std::string& name) const;  // -1 where there is none like it

private:
    int find(const std::string& name, int from, int to) const;
};
const Layouts& layouts();

}  // namespace rail::streets
