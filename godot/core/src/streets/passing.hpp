// What goes along the roads of towns and stands beside them (railroads.ui.pixel.kerbside), by what each is
// surfaced with and by the age of the streets: carts, carriages and cars driving and waiting at the kerb, people on
// foot, lamps, and before a road closed for a train those who wait for it to pass.
#pragma once

#include <array>
#include <optional>
#include <vector>

#include "hexes.hpp"
#include "roads.hpp"

namespace rail::streets {

// A road between two cells: which corners it joins, what it is surfaced with and how far either side of its
// middle it is closed for a train, in metres, nought where it isn't.
struct Road {
    Hexes::Key from, to;
    Surface surface = DIRT;
    double closed = 0.0;
    // On a map of squares, where no corner lies where such keys would put it: where its two ends lie, in cells. The
    // keys then only tell one road from another.
    std::optional<std::array<Point, 2>> lies = std::nullopt;
};

// Something along a road: where on the map, in cells, the way it faces in degrees, and how far along the road
// it reaches either way, in cells.
struct Passing {
    int model = 0;
    Point at;
    double way = 0.0;
    double reach = 0.0;
};

class Traffic {
public:
    explicit Traffic(int age);

    // Everything along a road, were nothing in its way. It goes by nothing but the road, so what is there stays as
    // the town round it changes.
    std::vector<Passing> along(const Road& road) const;

private:
    // Something that comes along roads of one surface, driving, waiting or on foot.
    struct Comes {
        int model = 0, looks = 0;  // of its first look, and how many it has
        double ahead = 0.0, aside = 0.0;
        double until = 0.0;  // how often it does or one before it, as a share of them all
    };
    using Roster = std::array<std::vector<Comes>, SURFACES>;
    struct Picked {
        int model = 0;
        double ahead = 0.0, aside = 0.0;
    };
    class Filled;

    Roster roster(const Value& who) const;
    static std::optional<Picked> pick(const Roster& roster, const Filled& road, int spot, int salt);
    void queue(Filled& road) const;
    void drive(Filled& road) const;
    void wait(Filled& road) const;
    void walk(Filled& road) const;
    void light(Filled& road) const;

    int age_;
    double room_ = 0.0;   // how long each room along a kerb is, in metres
    int lamp_ = 0;        // the model of the lamps along streets
    bool armed_ = false;  // they have arms, which reach over the road
    Roster driving_, waiting_, walking_, queueing_;
};

}  // namespace rail::streets
