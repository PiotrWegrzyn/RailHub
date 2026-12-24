#include "ports.hpp"

#include <algorithm>

#include "../money/goods.hpp"
#include "../tables.hpp"
#include "../trains/stock.hpp"
#include "amounts.hpp"
#include "events.hpp"

namespace rail {

namespace {

const std::vector<std::pair<Tier, std::vector<Good>>>& tiers() {
    static const auto TIERS = [] {
        std::vector<std::pair<Tier, std::vector<Good>>> found;
        for (const auto& [name, goods] : table("ports", "TIER_GOODS").dict())
            found.emplace_back(named<Tier>(name), names_in<Good>(goods));
        return found;
    }();
    return TIERS;
}

double store_months() {
    static const double MONTHS = table("ports", "STORE_MONTHS").real();
    return MONTHS;
}

template <class Key>
void add(Amounts<Key>& amounts, Key key, double amount) {
    for (auto& [one, held] : amounts) {
        if (one == key) {
            held += amount;
            return;
        }
    }
    amounts.emplace_back(key, amount);
}

template <class Key>
void set(Amounts<Key>& amounts, Key key, double amount) {
    for (auto& [one, held] : amounts) {
        if (one == key) {
            held = amount;
            return;
        }
    }
    amounts.emplace_back(key, amount);
}

template <class Key>
Dict as_dict(const Amounts<Key>& amounts) {
    Dict found;
    for (const auto& [one, amount] : amounts) found.set(name_of(one), amount);
    return found;
}

template <class Key>
Amounts<Key> amounts_from(const Value& read) {
    Amounts<Key> found;
    for (const auto& [name, amount] : read.dict()) found.emplace_back(named<Key>(name), amount.real());
    return found;
}

}  // namespace

Need need_of(Good good) { return named<Need>(name_of(good)); }

void Ports::load(const Value& read) {
    version_ = built_.version();
    for (const Value& one : read.list()) {
        Port port;
        for (const Value& slot : one["slots"].list())
            port.slots.push_back({named<Good>(slot["good"].text()), named<Tier>(slot["tier"].text()),
                                  slot["gives"].truth(), slot["picked"].truth()});
        for (const auto& [good, to] : one["ships"].dict()) port.ships.emplace_back(named<Good>(good), to.cell());
        port.store = amounts_from<Good>(one["store"]);
        port.landed = amounts_from<Good>(one["landed"]);
        const Value& month = one["month"];
        port.month = {amounts_from<Good>(month["gives"]), amounts_from<Need>(month["takes"]), amounts_from<Need>(month["stores"])};
        at_.emplace_back(one["cell"].cell(), std::move(port));
    }
}

Value Ports::value() const {
    return listed(all(), [](const auto& one) -> Value {
        const auto& [cell, port] = one;
        Dict ships;
        for (const auto& [good, to] : port.ships) ships.set(name_of(good), to);
        return Dict{{"cell", cell},
                    {"slots", listed(port.slots,
                                     [](const Slot& slot) -> Value {
                                         return Dict{{"good", name_of(slot.good)},
                                                     {"tier", name_of(slot.tier)},
                                                     {"gives", slot.gives},
                                                     {"picked", slot.picked}};
                                     })},
                    {"ships", std::move(ships)},
                    {"store", as_dict(port.store)},
                    {"landed", as_dict(port.landed)},
                    {"month", Dict{{"gives", as_dict(port.month.gives)},
                                   {"takes", as_dict(port.month.takes)},
                                   {"stores", as_dict(port.month.stores)}}}};
    });
}

std::optional<BuildingKind> Ports::kind_at(Cell cell) const {
    for (const Construction& one : built_.at(cell))
        if (const auto* building = std::get_if<Building>(&one); building != nullptr && is_port(building->kind))
            return building->kind;
    return std::nullopt;
}

const std::vector<std::pair<Cell, Port>>& Ports::all() const {
    follow();
    return at_;
}

const Port* Ports::at(Cell cell) const {
    follow();
    const auto found = std::ranges::find(at_, cell, &std::pair<Cell, Port>::first);
    return found == at_.end() ? nullptr : &found->second;
}

const Port* Ports::looked_at(Cell cell) const {
    if (at(cell) == nullptr && kind_at(cell)) draw_new();
    return at(cell);
}

Port* Ports::find(Cell cell) { return const_cast<Port*>(std::as_const(*this).at(cell)); }

// A port that goes and at once comes up elsewhere was moved aside, perhaps to where another one was cleared.
void Ports::follow() const {
    if (version_ == built_.version()) return;
    const auto changes = built_.changes_since(version_);
    version_ = built_.version();
    for (std::size_t i = 0; changes && i < changes->size(); ++i) {
        const Constructions::Change& gone = (*changes)[i];
        if (!gone.kind || !is_port(*gone.kind) || gone.count > 0) continue;
        const Constructions::Change* next = i + 1 < changes->size() ? &(*changes)[i + 1] : nullptr;
        if (next == nullptr || next->kind != gone.kind || next->count < 0) {
            std::erase_if(at_, [&](const auto& one) { return one.first == gone.cell; });
            continue;
        }
        for (auto& [cell, port] : at_) {
            if (cell == gone.cell) cell = next->cell;
            for (auto& [good, to] : port.ships)
                if (to == gone.cell) to = next->cell;
            std::erase_if(port.ships, [&](const auto& one) { return one.second == cell; });
        }
    }
    std::erase_if(at_, [&](const auto& one) { return !kind_at(one.first); });
}

double Ports::amount(const Slot& slot) const {
    static const By<Tier, double> VALUES(table("ports", "TIER_VALUES"), 0.0, [](const Value& v) { return v.real(); });
    const double base = VALUES[slot.tier] / price_of(slot.good);
    if (slot.gives) return base * make_factor(boards_, slot.good, boards_.year());
    return base * rise_of(boards_, BuildingKind::PORT, need_of(slot.good), boards_.year());
}

double Ports::load_of(Good good) const {
    static const double WAGONS = table("ports", "SHIP_WAGONS").real();
    return WAGONS * car_size(good, boards_.wagons());
}

void Ports::begin_month() {
    follow();
    for (auto& [cell, port] : at_) port.month = {gives_at(cell), takes_at(cell), stores_at(cell)};
}

Amounts<Good> Ports::gives_at(Cell cell) const {
    Amounts<Good> gives;
    const Port* port = looked_at(cell);
    if (port == nullptr) return gives;
    for (const Slot& slot : port->slots)
        if (slot.gives && boards_.good_exists(slot.good, boards_.year())) add(gives, slot.good, amount(slot));
    for (const auto& [good, held] : port->landed)
        if (held > EPSILON) add(gives, good, held);
    return gives;
}

Amounts<Need> Ports::takes_at(Cell cell) const {
    Amounts<Need> takes;
    const Port* port = looked_at(cell);
    if (port == nullptr) return takes;
    for (const Slot& slot : port->slots)
        if (!slot.gives && boards_.good_exists(slot.good, boards_.year())) add(takes, need_of(slot.good), amount(slot));
    return takes;
}

Amounts<Need> Ports::stores_at(Cell cell) const {
    Amounts<Need> stores;
    const Port* port = at(cell);
    if (port == nullptr) return stores;
    for (const auto& [good, to] : port->ships)
        if (const double room = store_months() * load_of(good) - amount_of(port->store, good); room > EPSILON)
            add(stores, need_of(good), room);
    return stores;
}

std::vector<Ports::Tiered> Ports::pick_choices() const {
    std::vector<Tiered> found;
    for (const auto& [tier, goods] : tiers())
        for (const Good good : goods)
            if (boards_.good_exists(good, boards_.year())) found.emplace_back(good, tier);
    return found;
}

std::vector<Good> Ports::ship_choices() const {
    std::vector<Good> found;
    for (const auto& [good, tier] : pick_choices())
        if (std::ranges::find(found, good) == found.end()) found.push_back(good);
    return found;
}

bool Ports::can_pick(Cell cell) const {
    return kind_at(cell) == BuildingKind::MEGA_PORT && controls_(cell, BuildingKind::MEGA_PORT);
}

Problem Ports::pick(Cell cell, std::optional<Tiered> good) {
    Port* port = find(cell);
    if (port == nullptr || !can_pick(cell)) return "Only a mega port you control gives a good you pick";
    if (good) {
        const auto choices = pick_choices();
        if (std::ranges::find(choices, *good) == choices.end()) return "No port gives " + name_of(good->first) + " now";
        if (std::ranges::any_of(port->slots, [&](const Slot& slot) { return slot.good == good->first && !slot.picked; }))
            return "The port trades in " + name_of(good->first) + " already";
    }
    std::erase_if(port->slots, [](const Slot& slot) { return slot.picked; });
    if (good) port->slots.push_back({good->first, good->second, true, true});
    return std::nullopt;
}

std::vector<Cell> Ports::controlled() const {
    std::vector<Cell> found;
    for (const auto& [cell, port] : all())
        if (controls_(cell, *kind_at(cell))) found.push_back(cell);
    std::ranges::sort(found);
    return found;
}

int Ports::most_ships(BuildingKind kind) {
    static const By<BuildingKind, int> SHIPS(table("ports", "SHIPS"), 0,
                                             [](const Value& v) { return static_cast<int>(v.integer()); });
    return SHIPS[kind];
}

Problem Ports::ship(Cell cell, Good good, std::optional<Cell> to) {
    Port* port = find(cell);
    const auto kind = kind_at(cell);
    const std::vector<Cell> mine = controlled();
    const auto is_mine = [&](Cell one) { return std::ranges::find(mine, one) != mine.end(); };
    if (port == nullptr || !kind || !is_mine(cell)) return "You don't control this port";
    const auto shipped = std::ranges::find(port->ships, good, &std::pair<Good, Cell>::first);
    if (!to) {
        if (shipped != port->ships.end()) port->ships.erase(shipped);
        return std::nullopt;
    }
    if (*to == cell || !is_mine(*to)) return "Ships sail only to another port you control";
    if (shipped != port->ships.end()) {
        shipped->second = *to;
        return std::nullopt;
    }
    const int most = most_ships(*kind);
    if (static_cast<int>(port->ships.size()) >= most)
        return "A " + name_of(*kind) + " ships at most " + std::to_string(most) + " goods";
    port->ships.emplace_back(good, *to);
    return std::nullopt;
}

void Ports::settle(const Went& went) {
    follow();
    for (auto& [cell, port] : at_) {
        for (const auto& [good, to] : port.ships) {
            double took = 0.0;
            for (const Slot& slot : port.slots)
                if (!slot.gives && slot.good == good) took += amount(slot);
            const double extra = std::max(went.got(cell, need_of(good)) - took, 0.0);
            set(port.store, good, amount_of(port.store, good) + extra);
        }
        for (auto& [good, held] : port.landed)
            if (const auto gone = went.share_gone(cell, good)) held *= 1.0 - *gone;
    }
    sail();
}

void Ports::sail() {
    const std::vector<Cell> mine = controlled();
    const auto is_mine = [&](Cell one) { return std::ranges::find(mine, one) != mine.end(); };
    for (auto& [cell, port] : at_) {
        for (const auto& [good, to] : port.ships) {
            Port* target = find(to);
            if (!is_mine(cell) || !is_mine(to) || target == nullptr) continue;
            const double load = load_of(good);
            const double room = store_months() * load - amount_of(target->landed, good);
            const double held = amount_of(port.store, good);
            const double carried = std::min({held, load, std::max(room, 0.0)});
            if (carried <= EPSILON) continue;
            set(port.store, good, held - carried);
            set(target->landed, good, amount_of(target->landed, good) + carried);
        }
    }
}

}  // namespace rail
