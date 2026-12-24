// What a month put up and took down near the player's stations (railroads.sim.summaries).
#include <algorithm>
#include <map>
#include <utility>
#include <vector>

#include "../building/building.hpp"
#include "../trade/points.hpp"
#include "growth.hpp"

namespace rail {

namespace {

// What changed in the cells a station gathers goods from: how many more or fewer of each kind stand there, in the
// order of place_of, and in which of them.
struct NearStation {
    Cell station;
    std::map<int, std::pair<BuildingKind, int>> changes;
    std::vector<Cell> cells;

    bool built(const Building& one) const {
        const auto change = changes.find(place_of(one.kind));
        return change != changes.end() && change->second.second > 0 && std::ranges::find(cells, one.cell) != cells.end();
    }
};

std::vector<NearStation> near_stations(const Growth::Changes& changes, const Constructions& built, const Stations& stations,
                                       const Grid& grid) {
    std::map<Cell, std::vector<std::pair<BuildingKind, int>>> moved;
    for (const auto& [what, many] : changes)
        if (many != 0) moved[what.cell].emplace_back(what.kind, many);
    std::vector<NearStation> found;
    if (moved.empty()) return found;
    for (const Cell station : built.stations()) {
        NearStation one = {station, {}, {}};
        for (const Near& near : grid.within_any(built.station_cells(station), stations.reach(station).collection)) {
            const auto here = moved.find(near.cell);
            if (here == moved.end()) continue;
            one.cells.push_back(near.cell);
            for (const auto& [kind, many] : here->second)
                one.changes.try_emplace(place_of(kind), kind, 0).first->second.second += many;
        }
        std::erase_if(one.changes, [](const auto& change) { return change.second.second == 0; });
        if (!one.changes.empty()) found.push_back(std::move(one));
    }
    return found;
}

}  // namespace

void Growth::enter_changes(Api& api) {
    api.question("month_changes", [this](const Args&) -> Value {
        Stations& stations = game_.module<Works>().stations();
        const std::vector<NearStation> near = near_stations(changes_, built_, stations, grid());
        if (near.empty()) return {};
        List told, fresh;
        for (const NearStation& one : near) {
            Dict changes;
            for (const auto& [place, change] : one.changes) changes.set(name_of(change.first), change.second);
            told.push_back(Dict{{"station", one.station},
                                {"name", stations.name(one.station)},
                                {"changes", std::move(changes)},
                                {"cells", listed(one.cells, [](Cell cell) { return cell; })}});
        }
        for (const auto& [what, many] : changes_)
            if (many > 0 && std::ranges::any_of(near, [&](const NearStation& one) { return one.built(what); }))
                fresh.push_back(Dict{{"cell", what.cell},
                                     {"kind", name_of(what.kind)},
                                     {"count", many},
                                     {"stood", census().in(what.cell, what.kind) - many}});
        return Dict{{"date", game_.clock.date_of(game_.months())},
                    {"months", game_.months()},
                    {"stations", std::move(told)},
                    {"built", std::move(fresh)}};
    });
}

}  // namespace rail
