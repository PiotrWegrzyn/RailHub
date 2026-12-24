// What the map's lenses show of the buildings, and the lines between those in a cell and the places they
// traded with last month (railroads.ui.map_overlays, supply_lines).
#include <algorithm>
#include <functional>
#include <map>
#include <optional>
#include <span>
#include <utility>

#include "../building/spots.hpp"
#include "../distance.hpp"
#include "amounts.hpp"
#include "trade.hpp"

namespace rail {

namespace {

using Ware = std::optional<Good>;  // nothing for work

// The places goods came from, or went to, and what of them, the most first.
using Places = std::map<int, std::vector<Ware>>;

// How far along a line what went lies on it: in its middle, but nearer where it comes from on each of two
// lines between the same places, so that neither's lies under the other's.
constexpr double MIDDLE = 1.0 / 2, NEARER = 1.0 / 3;

// Adds up what went between a cell and others, `here` and `there` the ends of it.
void add_places(Places& places, const std::vector<const std::vector<Sent>*>& sent, int cell, int Sent::*here, int Sent::*there) {
    std::map<int, std::map<Ware, double>> amounts;
    for (const auto* list : sent)
        for (const Sent& one : *list)
            if (one.*here == cell) amounts[one.*there][one.good] += one.amount;
    for (const auto& [place, goods] : amounts) {
        std::vector<std::pair<Ware, double>> most_first;
        for (const auto& [good, amount] : goods)
            if (amount > EPSILON) most_first.emplace_back(good, amount);
        std::ranges::stable_sort(most_first, std::greater{}, &std::pair<Ware, double>::second);
        for (const auto& [good, amount] : most_first) places[place].push_back(good);
    }
}

// Where a line may end in a cell: at a building there that takes, or else makes, any of the goods, at any
// where none does, and in its middle where no building stands, as at a station.
struct End {
    Cell cell;
    Point at;
    std::optional<BuildingKind> kind;

    Dict value() const {
        return {{"cell", cell}, {"x", at.x}, {"y", at.y}, {"kind", kind ? Value(name_of(*kind)) : Value()}};
    }
};

std::vector<End> ends_in(const Game& game, const Market& market, Cell cell, const std::vector<Ware>& goods, bool taking) {
    std::vector<End> trading, others;
    for (const Spot& spot : spots(game.built, game.land, cell)) {
        const Group& group = *market.find(spot.building.kind, cell);
        const bool trades = std::ranges::any_of(goods, [&](Ware good) { return taking ? market.takes(group, good) : market.gives(group, good); });
        (trades ? trading : others).push_back({cell, spot.at, spot.building.kind});
    }
    if (!trading.empty()) return trading;
    if (others.empty()) others.push_back({cell, game.land.grid().centre(cell), std::nullopt});
    return others;
}

}  // namespace

void Trade::enter_lenses(Api& api) {
    // How satisfied everything that traded in a cell last month was, each kind counting by how much it wants, so
    // that what came up there since tells how what it came from did; nothing where none did or nothing stands now.
    const auto satisfied = [](std::span<const Group> here) -> Value {
        double wanted = 0.0, got = 0.0;
        bool starving = false;
        if (std::ranges::all_of(here, [](const Group& group) { return group.count == 0; })) return {};
        for (const Group& group : here) {
            if (!group.traded || !group.satisfaction) continue;
            wanted += group.wanted;
            got += group.wanted * *group.satisfaction;
            starving |= *group.satisfaction <= 0;
        }
        if (wanted <= 0) return {};
        const double share = got / wanted;
        return Dict{{"cell", here.front().cell}, {"share", share}, {"mood", name_of(mood_of(share))}, {"starving", starving}};
    };
    api.question("satisfaction", [this, satisfied](const Args& args) -> Value {
        const Market& market = economy_.market();
        const std::span<const Group> groups = market.groups;
        if (args.find("cell")) {
            const Slice here = market.groups_at(args.cell("cell"));
            return satisfied(groups.subspan(static_cast<std::size_t>(here.first), static_cast<std::size_t>(here.last - here.first)));
        }
        List cells;
        for (std::size_t first = 0, last = 0; first < groups.size(); first = last) {
            while (last < groups.size() && groups[last].cell == groups[first].cell) ++last;
            if (Value one = satisfied(groups.subspan(first, last - first))) cells.push_back(std::move(one));
        }
        return cells;
    });
    api.question("towns", [this](const Args&) -> Value {
        return listed(towns_.all(), [](const auto& one) {
            const auto& [number, town] = one;
            return Dict{{"town", number}, {"cells", List(town.cells.begin(), town.cells.end())}, {"passengers", town.sends}};
        });
    });
    api.question("supply_lines", [this](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        const Grid& grid = game_.land.grid();
        const Market& market = economy_.market();
        const Slice here = market.groups_at(cell);
        if (game_.built.buildings_at(cell).empty()) return List{};
        const int flat = grid.flat(cell);
        const HandOuts& sent = economy_.went();
        Places came, went;
        add_places(came, {&sent.to_cells, &sent.from_stations}, flat, &Sent::to, &Sent::from);
        add_places(went, {&sent.to_cells, &sent.to_stations}, flat, &Sent::from, &Sent::to);
        // Works living off what came before show where that was from.
        for (const Source& source : sent.in_stock) {
            if (source.to != flat) continue;
            const bool stocked = std::ranges::any_of(market.groups.begin() + here.first, market.groups.begin() + here.last, [&](const Group& group) {
                const Want* want = market.want_of(group, source.need);
                return group.count > 0 && want != nullptr && want->stocked;
            });
            std::vector<Ware>& goods = came[source.from];
            if (stocked && std::ranges::find(goods, Ware(source.good)) == goods.end()) goods.push_back(source.good);
        }
        // What went from one building of the cell to another has its line among what came.
        went.erase(flat);
        List lines;
        for (const auto& [brings, places] : {std::pair(true, &came), std::pair(false, &went)})
            for (const auto& [place, goods] : *places) {
                if (goods.empty()) continue;
                std::optional<std::pair<End, End>> nearest;
                double least = 0.0;
                for (const End& near : ends_in(game_, market, cell, goods, brings))
                    for (const End& far : ends_in(game_, market, grid.cell(place), goods, !brings)) {
                        const double apart = distance(near.at, far.at);
                        if (apart == 0.0 || (nearest && apart >= least)) continue;
                        nearest = {near, far};
                        least = apart;
                    }
                if (!nearest) continue;
                const auto& [near, far] = *nearest;
                lines.push_back(Dict{{"brings", brings},
                                     {"goods", listed(goods, [](Ware good) { return good ? name_of(*good) : name_of(Need::WORK); })},
                                     {"goods_at", came.contains(place) && went.contains(place) ? NEARER : MIDDLE},
                                     {"from", (brings ? far : near).value()},
                                     {"to", (brings ? near : far).value()}});
            }
        return lines;
    });
}

}  // namespace rail
