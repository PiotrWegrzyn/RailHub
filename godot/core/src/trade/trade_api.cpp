// What windows ask of the player's shares of buildings and what they do with them.
#include "../tables.hpp"
#include "trade.hpp"

namespace rail {

namespace {

Value or_nothing(const auto& found) { return found ? Value(*found) : Value(); }

Value as_value(const Takings& taken) {
    return Dict{{"output", taken.output}, {"sold", taken.sold}, {"freight", taken.freight}};
}

Ledger::Place place_of(const Args& args) { return {named<BuildingKind>(args.text("kind")), args.cell("cell")}; }

}  // namespace

void Trade::enter_shares(Api& api) {
    const auto about = [this](Ledger::Place place) {
        const auto last = ledger_.last_year(place), next = ledger_.forecast(place);
        return Dict{{"cell", place.second},
                    {"kind", name_of(place.first)},
                    {"owned", owners_.owned(place)},
                    {"total", owners_.total(place)},
                    {"lot_price", or_nothing(owners_.lot_price(place))},
                    {"sellable", owners_.sellable(place)},
                    {"sellable_from", or_nothing(owners_.sellable_from(place))},
                    {"controls", owners_.controls(place)},
                    {"reserves", owners_.reserves(place)},
                    {"satisfaction", ledger_.satisfaction(place)},
                    {"last_year", last ? as_value(*last) : Value()},
                    {"this_year", as_value(ledger_.this_year(place))},
                    {"next_year", next ? as_value(*next) : Value()}};
    };
    api.question("shares", [this, about](const Args& args) -> Value {
        if (!args.has("cell"))
            return Dict{{"company", owners_.company()},
                        {"lots", listed(Owners::lots(), [](int one) { return one; })},
                        {"owned", listed(owners_.places(), about)}};
        std::vector<BuildingKind> kinds;
        for (const Building& building : game_.built.buildings_at(args.cell("cell")))
            if (std::ranges::find(kinds, building.kind) == kinds.end()) kinds.push_back(building.kind);
        return listed(kinds, [&](BuildingKind kind) { return about({kind, args.cell("cell")}); });
    });
    api.question("note_shares", [this](const Args&) -> Value {
        Dict found;
        for (const Cell cell : game_.built.cells())
            for (const Building& building : game_.built.buildings_at(cell)) {
                const Ledger::Place place = {building.kind, cell};
                const auto last = ledger_.last_year(place), next = ledger_.forecast(place);
                found.set(name_of(building.kind) + " " + std::to_string(cell.row) + "|" + std::to_string(cell.col),
                          List{or_nothing(owners_.lot_price(place)), owners_.owned(place), owners_.sellable(place),
                               last ? Value(last->yours()) : Value(), next ? Value(next->output) : Value()});
            }
        return found;
    });
    const auto answer = [](const Problem& problem) { return problem ? refused(*problem) : done(); };
    api.action("buy_shares", [this, answer](const Args& args) -> Value {
        return answer(owners_.buy(place_of(args), args.integer("shares")));
    });
    api.action("sell_shares", [this, answer](const Args& args) -> Value {
        return answer(owners_.sell(place_of(args), args.integer("shares")));
    });
    api.action("reserve_goods", [this, answer](const Args& args) -> Value {
        return answer(owners_.reserve(place_of(args), args.truth("on", true)));
    });
}

}  // namespace rail
