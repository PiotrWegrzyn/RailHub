// The land for sale around the map by name, and buying it.
#include <algorithm>

#include "../land_drawn.hpp"
#include "../money/money.hpp"
#include "../regrid.hpp"
#include "../words.hpp"
#include "building.hpp"

namespace rail {

namespace {

// Puts the places a lot brings to those stations are named after, each once.
void add_places(Value& known, const std::vector<Place>& more) {
    List& places = known.list();
    for (const Place& one : more) {
        const bool there = std::ranges::any_of(places, [&](const Value& held) {
            return held[0].text() == one.name && held[1].real() == one.lon && held[2].real() == one.lat;
        });
        if (!there) places.push_back(List{one.name, one.lon, one.lat, one.people});
    }
}

}  // namespace

// The game goes on on a bigger map with the lot on it, as another one that takes the place of this one.
Dict Works::buy_land(Lot lot) {
    if (!lots_.for_sale(lot)) return refused("This land isn't for sale.");
    const double price = lots_.price();
    if (const Problem short_of = game_.module<Money>().short_of(price, "This land")) return refused(*short_of);
    Lots lots = lots_;
    const Lots::Bought bought = lots.buy(lot);
    Dict start = regridded(game_, bought.land, bought.rows, bought.cols, bought.buildings);
    start.set("lots", lots.start());
    add_places(start["building"].dict()["places"], bought.names);
    auto next = std::make_unique<Game>(Value(std::move(start)), game_);
    next->module<Money>().pay(price, "land");
    game_.next = std::move(next);
    Dict found = done("Land bought for " + dollars(price) + ".");
    found.set("moved", List{bought.rows, bought.cols});
    found.set("middle_cell", lots.middle_cell(lot));
    return found;
}

void Works::enter_land(Api& api) {
    api.question("place_file", [this](const Args&) { return lots_.place(); });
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
        if (!lots_.any() || !lots_.known()) return {};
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
