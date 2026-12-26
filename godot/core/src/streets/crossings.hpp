// Where track crosses the roads of towns on the level and what closes those for a train
// (railroads.ui.pixel.crossings): from the third age of the streets on, sleepers lie between the rails there and a
// paved road has gates, later booms and then half barriers; a dirt track has a cross alone. Track running
// along the middle of a road lies in it as a tramway does, with nothing to close.
#pragma once

#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

#include "hexes.hpp"
#include "rails.hpp"
#include "roads.hpp"

namespace rail::streets {

// How track crosses a road: the way it runs, in degrees, how far from its middle the outermost track lies, in
// cells, and whether it runs along the road instead.
struct Crossing {
    double spread = 0.0;
    double way = 0.0;
    bool along = false;
    Surface surface = DIRT;
};

// A strip of what lies between the rails where a road crosses them: its middle on the map, the way the track runs,
// in degrees, how far from there its outermost track lies and how far along it the strip reaches either way, all in
// cells, and whether it is made of sleepers (0), slabs of concrete (1) or rubber (2).
struct Planks {
    Point at;
    double way = 0.0;
    double spread = 0.0, reach = 0.0;
    int made = 0;
};

// Something standing at a crossing: a side of what closes it, or the hut of who minds it.
struct Closure {
    int model = 0;
    Point at;
    double way = 0.0;
    bool hut = false;
};

class Crossings {
public:
    // With where track leaves its cells and what the road along each edge is surfaced with.
    Crossings(const Hexes& hexes, const Grid& grid, const std::vector<Leaving>& leaving,
              const std::vector<Surface>& surfaces, int age);

    const Crossing* at(int edge) const;
    // How far either side of its middle a road is closed, in metres, and nought for one that is not.
    double closed(int edge) const;
    // What stands at a road's crossing, a hut on the side of a viewer that way from it, in degrees.
    std::vector<Closure> closures(int edge, double viewer) const;
    const std::vector<Planks>& planks(int cell) const;

private:
    struct Paved {
        int edge = NONE;  // that the road runs along, NONE where the track only passes a corner
        Surface surface = DIRT;
        double near = 0.0, far = 0.0;
    };

    const std::string* look(Surface surface) const;
    std::optional<Paved> paved(const Leaving& one, const std::vector<Surface>& surfaces) const;
    void lay(const std::vector<Leaving>& leaving, const std::vector<Surface>& surfaces);

    const Hexes& hexes_;
    const Grid& grid_;
    int age_;
    std::unordered_map<int, Crossing> all_;
    std::unordered_map<int, std::vector<Planks>> planks_;  // by the cell they belong to
};

// On a map of squares, where track lies on small squares: what stands where track crosses a road at a spot of it, and
// what lies between the rails there, by the same rules. The spot is in cells, the track's way in degrees and how far
// from its middle its outermost track lies in cells; nothing lies between the rails before the age that begins in.
struct LevelCrossing {
    std::vector<Closure> closures;
    std::optional<Planks> planks;
};
LevelCrossing level_crossing(Point at, double way, double spread, Surface surface, int age, double viewer);

}  // namespace rail::streets
