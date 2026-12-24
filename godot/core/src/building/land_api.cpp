// The land for sale around the map by name, and buying it.
#include <algorithm>

#include "../growth/before_play.hpp"
#include "../land_drawn.hpp"
#include "../money/money.hpp"
#include "../places/world.hpp"
#include "../regrid.hpp"
#include "../words.hpp"
#include "building.hpp"

namespace rail {

namespace {

// What the growth of a game goes on with once land has joined it: the luck the land grew by, the one-off buildings that
// came up there and its military ground.
void join(Dict& growth, NewLand& land, const Lots::Bought& bought) {
    Growth& grown = land.history->growth();
    growth.set("luck", grown.luck().value());
    if (land.novelties.any()) growth["novelties"].dict().set("built", land.novelties.value()["built"]);
    List garrisons;
    for (const Value& one : growth["garrisons"].list())
        if (!bought.cells.contains(one.cell())) garrisons.push_back(one);
    for (const Cell cell : grown.garrisons())
        if (const Cell there = {cell.row + bought.lot_rows, cell.col + bought.lot_cols}; bought.cells.contains(there)) garrisons.push_back(there);
    growth.set("garrisons", std::move(garrisons));
}

}  // namespace

// The game goes on on a bigger map with the lot on it, as another one that takes the place of this one.
Dict Works::buy_land(Lot lot) {
    if (!lots_.for_sale(lot)) return refused("This land isn't for sale.");
    const double price = lots_.price();
    if (const Problem short_of = game_.module<Money>().short_of(price, "This land")) return refused(*short_of);
    Lots lots = lots_;
    NewLand land = grow_new_land(game_, lots.bare(lot));
    const Game& grown = land.history->game();
    const Lots::Bought bought = lots.buy(lot, grown.land);
    std::vector<Building> buildings;
    for (const Cell cell : grown.built.cells())
        for (const Building& one : grown.built.buildings_at(cell)) buildings.push_back({{cell.row + bought.lot_rows, cell.col + bought.lot_cols}, one.kind});
    Dict start = regridded(game_, bought.land, bought.rows, bought.cols, buildings);
    start.set("lots", lots.start());
    if (start.has("growth")) join(start["growth"].dict(), land, bought);
    if (List names = places::names_near(bought.land); !names.empty()) start["building"].dict().set("places", std::move(names));
    auto next = std::make_unique<Game>(Value(std::move(start)), game_);
    next->module<Money>().pay(price, "land");
    game_.next = std::move(next);
    Dict found = done("Land bought for " + dollars(price) + ".");
    found.set("moved", List{bought.rows, bought.cols});
    found.set("middle_cell", lots.middle_cell(lot));
    return found;
}

void Works::enter_land(Api& api) {
    api.question("land_offers", [this](const Args&) -> Value {
        if (!lots_.any()) return {};
        return Dict{{"bought", lots_.bought()},
                    {"price", lots_.price()},
                    {"lots", listed(lots_.shown(), [this](const auto& one) {
                         const auto& [lot, for_sale] = one;
                         Floats corners;
                         for (const Point& corner : lots_.corners(lot)) {
                             corners.push_back(static_cast<float>(corner.x));
                             corners.push_back(static_cast<float>(corner.y));
                         }
                         const Point middle = lots_.middle(lot);
                         return Dict{{"lot", as_value(lot)},
                                     {"offered", for_sale},
                                     {"corners", std::move(corners)},
                                     {"middle", List{middle.x, middle.y}},
                                     {"middle_cell", lots_.middle_cell(lot)}};
                     })}};
    });
    api.question("land_around", [this](const Args&) -> Value {
        if (!lots_.any()) return {};
        const Lots::Around around = lots_.around();
        Dict found = drawn(around.land, {static_cast<double>(around.left), around.top * around.land.grid().row_step()});
        found.set("top", around.top);
        found.set("left", around.left);
        Ints shown;
        for (const Lots::Whose one : around.whose) shown.push_back(static_cast<int>(one));
        found.set("shown", std::move(shown));
        return found;
    });
    api.action("buy_land", [this](const Args& args) { return buy_land(lot_from(args["lot"])); });
}

}  // namespace rail
