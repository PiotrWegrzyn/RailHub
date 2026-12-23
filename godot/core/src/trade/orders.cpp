// Which kinds of building a supply level could put up on this map now (railroads.sim.growth.order_shares).
#include <algorithm>

#include "../building/room.hpp"
#include "../money/goods.hpp"
#include "../tables.hpp"
#include "events.hpp"
#include "trade.hpp"

namespace rail {

By<BuildingKind, bool> Trade::orderable() const {
    const Boards& boards = game_.module<Boards>();
    const int year = this->year();
    By<Good, bool> made;
    for (const Group& group : economy_.market().groups)
        for (const auto& [good, amount] : group.rules->makes) made[good] |= group.count > 0;
    const auto is_made = [&](Need need) { return std::ranges::any_of(fits(need), [&](Good good) { return made[good]; }); };
    const auto opened = [&](BuildingKind kind) { return boards.era_come(kind_era(kind), year) && boards.kind_opened(kind, year); };
    // Something on the map makes each input a works must have, or one that stands in for it.
    const auto is_fed = [&](BuildingKind kind) {
        const Recipe* recipe = recipe_of(kind);
        if (recipe == nullptr) return true;
        const std::vector<Swap> swaps = kinds_.swaps(kind, *recipe, year);
        const auto inputs = recipe->inputs(boards, year);
        return std::ranges::all_of(inputs, [&](const auto& input) {
            return is_made(input.first) || std::ranges::any_of(swaps, [&](const Swap& swap) {
                       return swap.instead_of == input.first && is_made(swap.need);
                   });
        });
    };
    By<BuildingKind, bool> found;
    for (const Value& line : table("ladders", "LADDERS").list()) {
        const auto kind = named<BuildingKind>(line["kinds"][0].text());
        found[kind] = line["from_year"].integer() <= year && opened(kind) && !orders_ended(kind, year) && is_fed(kind) && has_land_for(kind);
    }
    for (const auto& [name, burns] : table("goods", "PLANT_BURNS").dict())
        found[named<BuildingKind>(name)] = opened(named<BuildingKind>(name)) && is_made(named<Need>(burns[0].text()));
    return found;
}

bool Trade::has_land_for(BuildingKind kind) const {
    std::optional<bool>& known = has_land_[kind];
    if (known) return *known;
    const Land& land = game_.land;
    known = false;
    for (int flat = 0; flat < land.grid().count() && !*known; ++flat) {
        const Cell cell = land.grid().cell(flat);
        known = !land.is_locked(cell) && suits(kind, land, cell).value_or(0.0) > 0;
    }
    return *known;
}

}  // namespace rail
