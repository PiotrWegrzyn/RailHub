// What is laid out on the plots of a town cell (railroads.ui.pixel.plots): each cell takes its layouts in an
// order of its own, none of them twice, each turned to its sixth and some of them mirrored, a fence along the
// road and in some cells another between one garden and the next.
#pragma once

#include <array>
#include <functional>
#include <map>
#include <string>
#include <utility>
#include <vector>

#include "../grid.hpp"
#include "layouts.hpp"
#include "things.hpp"

namespace rail::streets {

// A layout of a cell: its number (Layouts::all), the sixth it starts from, whether it is mirrored and its
// place among those of its cell.
struct LaidOut {
    int layout = 0;
    int side = 0;
    bool mirrored = false;
    int part = 0;
};

class Plots {
public:
    // In an age of the streets, looked at from so many degrees round from east through south.
    Plots(int age, double viewer);

    std::vector<LaidOut> laid(Cell cell, const Sixths& sixths) const;
    // Puts everything on a cell's plots where it stands, but for what would stand on the bed of track: `free` says
    // whether what reaches straight from one spot to another lies on none. The spots and the middle of the cell are in
    // cells.
    using Free = std::function<bool(Point, Point)>;
    void stand(Cell cell, Point middle, const Sixths& sixths, const Free& free, Standing& standing) const;

private:
    // One look a spot may have: of a thing, of someone from the roads, or of a tree of the map.
    struct Pick {
        int model = NO_MODEL;
        int ways = 0;  // how many ways turned a thing looks different, 0 for who comes from the roads
        int tree = 0, look = 0, looks = 1;
        static constexpr int NO_MODEL = -1;
    };
    struct Choice {
        std::vector<Pick> picks;
        bool folk = false, front = false, tall = false;
    };
    struct Spot {
        const Put* put = nullptr;
        const Choice* choice = nullptr;
        int place = 0;       // among those like it in its layout
        bool inner = false;  // where something in the middle of the cell would stand
    };

    const Choice& choice(const std::vector<std::string>& what);
    std::vector<int> order(Filler kind, Cell cell) const;
    const std::string* fence(Filler kind, Cell cell) const;
    bool hides(int built, Point at) const;
    double towards(double way) const;  // how squarely something facing that way faces the viewer, -1 to 1

    int age_;
    double viewer_;
    Point to_viewer_;
    // For each kind of plot the layouts it may take in this age and how often each, and the same of fences.
    std::array<std::vector<std::pair<int, double>>, FILLERS> offered_, fences_;
    std::map<std::vector<std::string>, Choice> choices_;
    std::vector<std::vector<Spot>> spots_;  // by layout
};

}  // namespace rail::streets
