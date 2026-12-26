// Who takes what the buildings in a cell make, and how far it goes by itself (railroads.ui.map_overlays).
#include <algorithm>

#include "../money/goods.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"
#include "building.hpp"

namespace rail {

namespace {

int reach_of(Good good) {
    static const int LOCAL = static_cast<int>(table("reach", "LOCAL_REACH").integer());
    static const int BY_WIRE = static_cast<int>(table("reach", "WIRED_REACH").integer());
    return is_wired(good) ? BY_WIRE : LOCAL;
}

}  // namespace

void Works::enter_takers(Api& api) {
    api.question("takers", [this](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        const Grid& grid = game_.land.grid();
        const Kinds& kinds = game_.module<Trade>().kinds();
        const int year = game_.clock.year_of(game_.months());
        const auto only = args.has("kind") ? find_named<BuildingKind>(args.text("kind")) : std::nullopt;
        By<Need, int> reach(-1);
        int furthest = -1;
        for (const Building& maker : game_.built.buildings_at(cell)) {
            if (only && maker.kind != *only) continue;
            for (const auto& [good, most] : kinds.of(maker.kind, year).makes) {
                const int steps = reach_of(good);
                furthest = std::max(furthest, steps);
                for (const Need need : meets(good)) reach[need] = std::max(reach[need], steps);
            }
        }
        List cells, ring;
        for (const Near& near : grid.within(cell, std::max(furthest, 0)))
            if (std::ranges::any_of(game_.built.buildings_at(near.cell), [&](const Building& one) {
                    return std::ranges::any_of(kinds.of(one.kind, year).needs, [&](const auto& need) { return near.away <= reach[need.first]; });
                }))
                cells.push_back(near.cell);
        if (!cells.empty())
            for (const Near& near : grid.within(cell, furthest)) ring.push_back(near.cell);
        return Dict{{"cells", std::move(cells)}, {"ring", std::move(ring)}};
    });
}

}  // namespace rail
