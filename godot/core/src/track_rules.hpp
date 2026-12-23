// What the land means for track: where it can be laid, what it costs there, how fast trains run over
// it and what it is carried by.
#pragma once

#include <string>

#include "land.hpp"

namespace rail {

struct TrackRules {
    bool can_build = false;
    double cost_factor;         // how much planning a way avoids it
    double speed_factor = 0.0;  // the share of their top speed trains run at
    double price_factor = 0.0;  // what a cell costs against track on flat land
    double burn_factor = 1.0;   // what trains burn against flat land
};

struct BridgeKind {
    std::string name;
    int tracks = 1;  // the most side by side
    double price_factor = 1.0;
    double speed_factor = 1.0;
    bool over_track = false;  // goes over track on land as a flyover
    bool electric = false;    // takes overhead wires
    bool maglev = false;      // takes a guideway
};

const BridgeKind& bridge_kind(Bridge bridge);
bool carries(Bridge bridge, int tracks, bool electric = false, bool maglev = false);

// Laying track on this bed on this ground, on a bridge of this kind; a flyover's price takes in the
// ramps on both sides. Whether there is track under a flyover is the caller's to check.
TrackRules track_rules_for(const Ground& ground, TrackBed bed = TrackBed::GROUND, Bridge bridge = Bridge::WOOD);
// The ramp in the cell before and after a flyover.
const TrackRules& ramp_rules();

// "ground", "tunnel", "steel bridge", or "steel flyover" over track.
std::string bed_name(TrackBed bed, Bridge bridge, bool over_track = false);

}  // namespace rail
