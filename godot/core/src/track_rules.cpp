#include "track_rules.hpp"

#include <array>

#include "tables.hpp"

namespace rail {

namespace {

TrackRules read_rules(const Value& found) {
    return {found["can_build"].truth(), found["cost_factor"].real(), found["speed_factor"].real(),
            found["price_factor"].real(), found["burn_factor"].real()};
}

struct Rules {
    std::array<TrackRules, 3> on_relief;
    TrackRules none, tunnel, ramp;
    std::array<BridgeKind, 4> bridges;
    std::array<TrackRules, 4> on_bridge;
    double stream = 1.0, ramp_price = 0.0;

    Rules() {
        const char* const from = "track_rules";
        for (const Relief relief : all_of<Relief>())
            on_relief[static_cast<std::size_t>(relief)] = read_rules(table(from, "RELIEF_RULES")[name_of(relief)]);
        none = read_rules(table(from, "NO_TRACK"));
        tunnel = read_rules(table(from, "TUNNEL_RULES"));
        ramp = read_rules(table(from, "RAMP_RULES"));
        stream = table(from, "STREAM_FACTOR").real();
        ramp_price = table(from, "RAMP_PRICE_FACTOR").real();
        for (const Bridge bridge : all_of<Bridge>()) {
            const Value& found = table(from, "BRIDGES")[name_of(bridge)];
            bridges[static_cast<std::size_t>(bridge)] = {
                found["name"].text(),       static_cast<int>(found["tracks"].integer()), found["price_factor"].real(),
                found["speed_factor"].real(), found["over_track"].truth(),                found["electric"].truth(),
                found["maglev"].truth()};
            on_bridge[static_cast<std::size_t>(bridge)] = read_rules(table(from, "BRIDGE_RULES")[name_of(bridge)]);
        }
    }
};

const Rules& rules() {
    static const Rules found;
    return found;
}

}  // namespace

const BridgeKind& bridge_kind(Bridge bridge) { return rules().bridges[static_cast<std::size_t>(bridge)]; }

const TrackRules& ramp_rules() { return rules().ramp; }

bool carries(Bridge bridge, int tracks, bool electric, bool maglev) {
    const BridgeKind& kind = bridge_kind(bridge);
    return tracks <= kind.tracks && (kind.electric || !electric) && (kind.maglev || !maglev);
}

TrackRules track_rules_for(const Ground& ground, TrackBed bed, Bridge bridge) {
    const Rules& all = rules();
    if (bed == TrackBed::BRIDGE) {
        const BridgeKind& kind = bridge_kind(bridge);
        TrackRules found = all.on_bridge[static_cast<std::size_t>(bridge)];
        if (ground.terrain == Terrain::RIVER || ground.terrain == Terrain::LAKE) return found;
        if (kind.over_track && ground.terrain == Terrain::LAND && ground.relief != Relief::MOUNTAINS) {
            found.price_factor += all.ramp_price;
            return found;
        }
        return all.none;
    }
    if (bed == TrackBed::TUNNEL)
        return ground.terrain == Terrain::LAND && ground.relief == Relief::MOUNTAINS ? all.tunnel : all.none;
    if (ground.terrain != Terrain::LAND) return all.none;
    TrackRules found = all.on_relief[static_cast<std::size_t>(ground.relief)];
    if (ground.stream && found.can_build) {
        found.cost_factor *= all.stream;
        found.price_factor *= all.stream;
    }
    return found;
}

std::string bed_name(TrackBed bed, Bridge bridge, bool over_track) {
    if (bed != TrackBed::BRIDGE) return name_of(bed);
    return bridge_kind(bridge).name + (over_track ? " flyover" : " bridge");
}

}  // namespace rail
