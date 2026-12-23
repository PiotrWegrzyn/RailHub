// Where track has overhead wires, and where they stop while track without them goes on, which an electric
// train can't pass (railroads.ui.wires_lens).
#pragma once

#include <array>
#include <vector>

#include "../constructions.hpp"
#include "lines.hpp"

namespace rail {

struct Wires {
    // A piece of track with rails, or the track through a station or a shed, along its middle in metres on
    // the map.
    struct Line {
        Track piece;
        Path3 middle;
        std::array<bool, 2> stops{};  // whether no track like it goes on from its ends
    };
    // Track without wires where those before it end: how much of its way in from its first end.
    struct Gap {
        Track piece;
        double share = 0.0;
        Spot3 at{};
    };

    std::vector<Line> lines;
    std::vector<Gap> gaps;
};

Wires wires_of(const Constructions& built, const Land& land);

}  // namespace rail
