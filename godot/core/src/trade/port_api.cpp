// What windows ask of a port and do with one the player controls (railroads.ui.port_window).
#include <algorithm>

#include "../tables.hpp"
#include "amounts.hpp"
#include "trade.hpp"

namespace rail {

void Trade::enter_ports(Api& api) {
    api.question("port", [this](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        const Port* port = ports_.looked_at(cell);
        const auto kind = ports_.kind_at(cell);
        if (port == nullptr || !kind) return {};
        const Market& market = economy_.market();
        const Group& group = *market.find(*kind, cell);
        const auto last_month = [&](const Slot& slot) -> Value {
            if (!group.traded) return {};
            const Make* make = market.make_of(group, slot.good);
            const Want* want = market.want_of(group, need_of(slot.good));
            const auto [went, all] = slot.gives ? std::pair(make == nullptr ? 0.0 : make->given, make == nullptr ? 0.0 : make->could)
                                                : std::pair(want == nullptr ? 0.0 : want->got, want == nullptr ? 0.0 : want->wanted);
            return all > EPSILON ? ports_.amount(slot) * std::min(went / all, 1.0) : 0.0;
        };
        const auto slots = [&](bool gives) {
            List found;
            for (const Slot& slot : port->slots)
                if (slot.gives == gives)
                    found.push_back(Dict{{"good", name_of(slot.good)},
                                         {"tier", name_of(slot.tier)},
                                         {"picked", slot.picked},
                                         {"amount", ports_.amount(slot)},
                                         {"last", last_month(slot)}});
            return found;
        };
        static const double MONTHS = table("ports", "STORE_MONTHS").real();
        Dict landed;
        for (const auto& [good, amount] : port->landed)
            if (amount > 0) landed.set(name_of(good), amount);
        std::vector<Cell> others = ports_.controlled();
        const bool controlled = std::erase(others, cell) > 0;
        return Dict{{"cell", cell},
                    {"kind", name_of(*kind)},
                    {"gives", slots(true)},
                    {"takes", slots(false)},
                    {"landed", std::move(landed)},
                    {"ships", listed(port->ships,
                                     [&](const auto& ship) {
                                         const auto& [good, to] = ship;
                                         return Dict{{"good", name_of(good)},
                                                     {"to_cell", to},
                                                     {"held", amount_of(port->store, good)},
                                                     {"room", MONTHS * ports_.load_of(good)}};
                                     })},
                    {"most_ships", Ports::most_ships(*kind)},
                    {"ship_wagons", table("ports", "SHIP_WAGONS")},
                    {"controlled", controlled},
                    {"can_pick", ports_.can_pick(cell)},
                    {"pick_choices", listed(ports_.pick_choices(),
                                            [](const Ports::Tiered& one) {
                                                return Dict{{"good", name_of(one.first)}, {"tier", name_of(one.second)}};
                                            })},
                    {"ship_choices", listed(ports_.ship_choices(), [](Good good) { return name_of(good); })},
                    {"target_cells", List(others.begin(), others.end())}};
    });
    const auto answer = [](const Problem& problem) { return problem ? refused(*problem) : done(); };
    api.action("pick_port_good", [this, answer](const Args& args) -> Value {
        const std::string tier = args.text("tier", "");
        return answer(ports_.pick(args.cell("cell"), tier.empty() ? std::nullopt
                                                                  : std::optional(Ports::Tiered(named<Good>(args.text("good")), named<Tier>(tier)))));
    });
    api.action("ship_goods", [this, answer](const Args& args) -> Value {
        const Value* to = args.find("to");
        return answer(ports_.ship(args.cell("cell"), named<Good>(args.text("good")),
                                  to == nullptr || to->is_null() ? std::nullopt : std::optional(to->cell())));
    });
}

}  // namespace rail
