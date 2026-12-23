// What a station would have where the player is about to put one: its first month there, joined to another,
// tried on the buildings around (railroads.sim.station_trade.StationTrade.preview).
#include <algorithm>
#include <functional>
#include <tuple>

#include "../building/building.hpp"
#include "../tables.hpp"
#include "../trains/trains.hpp"
#include "amounts.hpp"
#include "points.hpp"
#include "trade.hpp"

namespace rail {

namespace {

template <class Key>
List most_first(const By<Key, double>& amounts) {
    std::vector<std::pair<Key, double>> found;
    for (const Key one : all_of<Key>())
        if (amounts[one] > EPSILON) found.emplace_back(one, amounts[one]);
    std::ranges::stable_sort(found, std::greater{}, &std::pair<Key, double>::second);
    return listed(found, [](const auto& one) { return Dict{{"good", name_of(one.first)}, {"amount", one.second}}; });
}

}  // namespace

// The stations standing around take their part too, and nothing any of them does is kept.
void Trade::try_month(Cell cell, Goods& gathers, Needs& short_of) {
    static const int TRIAL = static_cast<int>(table("station_trade", "TRIAL_RADIUS").integer());
    const Stations& places = game_.module<Works>().stations();
    const Boards& boards = game_.module<Boards>();
    std::vector<Cell> cells;
    for (const Near& near : game_.land.grid().within(cell, TRIAL)) cells.push_back(near.cell);
    std::ranges::sort(cells);
    std::vector<StationMonth> stations = orders();
    std::erase_if(stations, [&](const StationMonth& one) { return !std::ranges::binary_search(cells, one.station); });
    StationMonth& fresh = stations.emplace_back();
    fresh.station = cell;
    StationStore empty;
    empty.cars = station_cars(1, 0);
    empty.generation = boards.wagons();
    for (const Good good : all_of<Good>()) fresh.room[good] = empty.limit(good);

    Ports ports = ports_;
    ports.begin_month();
    Market trial = economy_.apart(cells, ports);
    for (StationMonth& one : stations) one.post = &trial.post(one.station, places.reach(one.station), game_.built);
    Needs needed = Economy::needed(trial, *fresh.post, false);
    MonthOfTrade month(trial, boards, stations);
    month.exchange();
    for (const Good good : all_of<Good>()) gathers[good] += fresh.gathered[good] + fresh.owned_brought[good] + fresh.owned_reserved[good];
    for (const int g : fresh.post->groups)
        for (int i = trial.groups[g].wants.first; i < trial.groups[g].wants.last; ++i) needed[trial.wants[i].need] -= trial.wants[i].local;
    for (const Need need : all_of<Need>()) short_of[need] += std::max(needed[need], 0.0);
}

// Where a station stands already: what it gathered last month, or before its first what the last one left over
// around it, and what that left wanting.
void Trade::last_month_at(Cell cell, Goods& gathers, Needs& short_of) {
    const Market& market = economy_.market();
    const Reach reach = economy_.post(cell).reach;
    const int number = game_.land.grid().flat(cell);
    bool gathered = store(cell).counted() && game_.module<Trains>().joined(cell);
    for (const Sent& one : economy_.went().to_stations) {
        if (one.to != number) continue;
        gathers[*one.good] += one.amount;
        gathered = true;
    }
    for (const Near& near : game_.land.grid().within_any(game_.built.station_cells(cell), reach.collection)) {
        const Slice here = market.groups_at(near.cell);
        for (int g = here.first; g < here.last; ++g) {
            const Group& group = market.groups[g];
            for (int i = group.makes.first; !gathered && i < group.makes.last; ++i)
                if (!is_wired(market.makes[i].good)) gathers[market.makes[i].good] += market.makes[i].left();
            if (near.away > reach.delivery) continue;
            for (int i = group.wants.first; i < group.wants.last; ++i)
                if (const Want& want = market.wants[i]; want.asks && !is_by_wire(want.need))
                    short_of[want.need] += std::max(want.lacked() - want.taken, 0.0);
        }
    }
}

List Trade::reached_from(Cell station) const {
    std::vector<std::tuple<int, int, BuildingKind, int>> around;  // the most points first, then as the tables have them
    const int reach = game_.module<Works>().stations().reach(station).delivery;
    for (const Near& near : game_.land.grid().within_any(game_.built.station_cells(station), reach))
        for (const Building& one : game_.built.buildings_at(near.cell)) {
            const auto same = std::ranges::find_if(around, [&](const auto& row) { return std::get<2>(row) == one.kind; });
            if (same != around.end()) ++std::get<3>(*same);
            else around.emplace_back(0, place_of(one.kind), one.kind, 1);
        }
    for (auto& [order, place, kind, many] : around) order = -many * points_of(kind).second;
    std::ranges::sort(around);
    return listed(around, [](const auto& row) {
        const auto& [order, place, kind, many] = row;
        const auto [points, each] = points_of(kind);
        return Dict{{"kind", name_of(kind)}, {"count", many}, {"points", name_of(points)}, {"each", each}};
    });
}

void Trade::enter_preview(Api& api) {
    api.question("station_preview", [this](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        if (!game_.land.grid().contains(cell)) return {};
        Goods gathers;
        Needs short_of;
        const bool fresh = game_.built.station_at(cell) == nullptr;
        if (std::ranges::any_of(economy_.market().groups, &Group::traded)) {
            if (fresh) try_month(cell, gathers, short_of);
            else last_month_at(cell, gathers, short_of);
        }
        for (const auto& [good, amount] : economy_.travellers(economy_.post(cell), false)) {
            gathers[good] += amount;
            short_of[need_of(good)] += amount;
        }
        return Dict{{"counted", fresh},
                    {"gathers", most_first(gathers)},
                    {"short", most_first(short_of)},
                    {"reached", reached_from(cell)}};
    });
}

}  // namespace rail
