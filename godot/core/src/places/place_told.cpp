// A new game's place in whole, for tools/godot/land_apart.py.
#include <algorithm>
#include <cstdlib>

#include "lot_plan.hpp"
#include "place_map.hpp"

namespace rail::places {

namespace {

template <class T>
Value as(const T& one) {
    return as_value(one);
}

std::set<Lot> lots_within(int steps) {
    std::set<Lot> found;
    for (int q = -steps; q <= steps; ++q)
        for (int r = -steps; r <= steps; ++r)
            if (std::abs(q + r) <= steps) found.insert({q, r});
    return found;
}

// What a station in each cell is named after.
List names_of(const Land& land, const List& places) {
    PlaceNames names(land);
    names.load(Dict{{"places", places}, {"names", List()}, {"numbered", 0}});
    List found;
    for (int flat = 0; flat < land.grid().count(); ++flat) {
        const auto town = names.town_at(land.grid().cell(flat));
        found.push_back(town ? Value(*town) : Value());
    }
    return found;
}

}  // namespace

Value place_told(const std::string& map, std::int64_t seed, int rings) {
    const auto place = place_map(map, seed);
    const LotPlan plan = LotPlan::of_new_game(map, *place);
    const Land start = plan.land_of(start_lots(), *place);
    const List places = names_near(start);
    return Dict{{"radius", plan.radius()},
                {"middle", plan.middle()},
                {"start", start.start()},
                {"around", place->window(plan.window_of(lots_within(1 + rings))).start()},
                {"offers", listed(plan.offers(start_lots(), *place), as<Lot>)},
                {"places", places},
                {"names", names_of(start, places)}};
}

}  // namespace rail::places
