// What is asked of the buildings: what each got, made and holds.
#include <algorithm>

#include "../tables.hpp"
#include "trade.hpp"

namespace rail {

void Trade::enter_works(Api& api) {
    api.question("note_works", [this](const Args&) -> Value {
        const Market& market = economy_.market();
        Dict found;
        for (const Group& group : market.groups) {
            if (!group.traded) continue;
            Dict one, got, gave, stock;
            for (int i = group.wants.first; i < group.wants.last; ++i) {
                const Want& want = market.wants[i];
                if (want.asks && (want.got != 0.0 || want.wanted != 0.0)) got.set(name_of(want.need), List{want.got, want.wanted});
                if (want.stock != 0.0) stock.set(name_of(want.need), want.stock);
            }
            for (int i = group.makes.first; i < group.makes.last; ++i) {
                const Make& make = market.makes[i];
                const double left = std::max(make.offered - make.given, 0.0);
                if (make.given != 0.0 || left != 0.0) gave.set(name_of(make.good), List{make.given, left});
            }
            one.set("satisfied", group.satisfaction ? Value(*group.satisfaction) : Value());
            for (auto [name, amounts] : {std::pair("got", &got), std::pair("gave", &gave), std::pair("stock", &stock)})
                if (!amounts->empty()) one.set(name, std::move(*amounts));
            found.set(name_of(group.kind) + "|" + std::to_string(group.cell.row) + "|" + std::to_string(group.cell.col), std::move(one));
        }
        return found;
    });
}

}  // namespace rail
