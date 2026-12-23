// Where trains waiting in an engine shed stand (railroads.sim.sheds): in the stalls of a roundhouse
// fanned round the back of its turntable, their fronts out of the doors.
#pragma once

#include <vector>

#include "../constructions.hpp"

namespace rail {

// The stalls of a roundhouse at a level, the middle ones first, as trains take them.
std::vector<int> stalls(int level);
// The end of the shed's track its lead runs out by: the one track or a station joins, else the one
// nearer its station.
int lead_end(const Grid& grid, const Constructions& built, Cell shed);
struct StallWay {
    Point back, door, turntable;
};
StallWay stall_way(const Grid& grid, const Constructions& built, Cell shed, int stall);
// The way a train in a stall stands on, its front at the end of it.
std::vector<Point> standing_in(const Grid& grid, const Constructions& built, Cell shed, int stall);

}  // namespace rail
