// The goods a port draws (railroads.sim.ports): one it gives and one it takes of the lower tiers; two of a size
// make one of the next, which gives one good more of the higher tiers. It gives what is made near it only a
// little and takes what is made there more, or else any.
#include <algorithm>
#include <array>

#include "../building/dice.hpp"
#include "../money/goods.hpp"
#include "../tables.hpp"
#include "points.hpp"
#include "ports.hpp"

namespace rail {

namespace {

const std::vector<BuildingKind>& sizes() {
    static const auto SIZES = names_in<BuildingKind>(table("constructions", "PORT_KINDS"));
    return SIZES;
}

bool trades_in(const std::vector<Slot>& slots, Good good) {
    return std::ranges::find(slots, good, &Slot::good) != slots.end();
}

void add(Amounts<Good>& amounts, Good good, double amount) {
    const auto held = std::ranges::find(amounts, good, &std::pair<Good, double>::first);
    if (held != amounts.end()) held->second += amount;
    else amounts.emplace_back(good, amount);
}

// Draws one good of these tiers, to give or to take, into what a port trades in.
void draw(std::vector<Slot>& slots, const By<Good, double>& made, Dice& dice, const char* tiers, bool gives, const Boards& boards) {
    static const By<Tier, double> VALUES(table("ports", "TIER_VALUES"), 0.0, [](const Value& v) { return v.real(); });
    static const By<Tier, std::vector<Good>> GOODS(table("ports", "TIER_GOODS"), {}, names_in<Good>);
    std::vector<Slot> all, fitting;
    for (const Tier tier : names_in<Tier>(table("ports", tiers)))
        for (const Good good : GOODS[tier])
            if (!trades_in(slots, good) && boards.good_exists(good, boards.year())) all.push_back({good, tier, gives});
    const auto keep = [&](const auto& fits) { std::ranges::copy_if(all, std::back_inserter(fitting), fits); };
    keep([&](const Slot& one) { return (made[one.good] * price_of(one.good) < VALUES[one.tier]) == gives; });
    if (fitting.empty() && !gives) keep([&](const Slot& one) { return made[one.good] > 0; });
    if (fitting.empty()) fitting = all;
    if (!fitting.empty()) slots.push_back(fitting[dice.below(static_cast<std::uint32_t>(fitting.size()))]);
}

}  // namespace

std::vector<Slot> Ports::drawn(BuildingKind kind, Cell cell, const By<Good, double>& made, std::uint32_t salt) const {
    const auto size = static_cast<std::uint32_t>(std::ranges::find(sizes(), kind) - sizes().begin());
    const std::array seed = {static_cast<std::uint32_t>(cell.row), static_cast<std::uint32_t>(cell.col),
                             static_cast<std::uint32_t>(boards_.year()), size, salt};
    Dice dice{std::span<const std::uint32_t>(seed)};
    std::vector<Slot> slots;
    if (size == 0) {
        draw(slots, made, dice, "LOW_TIERS", true, boards_);
        draw(slots, made, dice, "LOW_TIERS", false, boards_);
        return slots;
    }
    for (const std::uint32_t part : {1, 2})
        for (const Slot& one : drawn(sizes()[size - 1], cell, made, 2 * salt + part))
            if (!trades_in(slots, one.good)) slots.push_back(one);
    draw(slots, made, dice, "HIGH_TIERS", true, boards_);
    return slots;
}

By<Good, double> Ports::made_near(Cell cell) const {
    static const int RADIUS = static_cast<int>(table("ports", "DRAW_RADIUS").integer());
    By<BuildingKind, int> count(0);
    std::vector<BuildingKind> kinds;
    for (const Cell near : built_.cells()) {
        if (land_.grid().steps_between(cell, near) > RADIUS) continue;
        for (const Construction& one : built_.at(near))
            if (const auto* building = std::get_if<Building>(&one); building != nullptr && !is_port(building->kind))
                if (count[building->kind]++ == 0) kinds.push_back(building->kind);
    }
    std::ranges::sort(kinds, {}, place_of);
    By<Good, double> found(0.0);
    for (const BuildingKind kind : kinds) {
        const Recipe* recipe = recipe_of(kind);
        if (recipe == nullptr) {
            for (const auto& [good, amount] : kinds_.of(kind, boards_.year()).makes) found[good] += count[kind] * amount;
            continue;
        }
        found[recipe->makes] += count[kind] * recipe->most;
        for (const auto& [good, share] : recipe->also) found[good] += count[kind] * (recipe->most * share);
        if (recipe->other) found[recipe->other->makes] += count[kind] * recipe->other->most;
    }
    return found;
}

std::optional<Port> Ports::take(Cell cell) {
    follow();
    const auto found = std::ranges::find(at_, cell, &std::pair<Cell, Port>::first);
    if (found == at_.end()) return std::nullopt;
    Port port = std::move(found->second);
    at_.erase(found);
    return port;
}

void Ports::merge(Cell cell, BuildingKind kind, const std::vector<std::pair<Cell, Port>>& parts) {
    follow();
    const auto is_gone = [&](Cell one) { return one == cell || std::ranges::find(parts, one, &std::pair<Cell, Port>::first) != parts.end(); };
    const auto size = static_cast<std::uint32_t>(std::ranges::find(sizes(), kind) - sizes().begin());
    const std::array seed = {static_cast<std::uint32_t>(cell.row), static_cast<std::uint32_t>(cell.col),
                             static_cast<std::uint32_t>(boards_.year()), size, std::uint32_t{0}};
    Dice dice{std::span<const std::uint32_t>(seed)};
    Port port;
    for (const auto& [at, part] : parts) {
        if (at == cell) port.month = part.month;
        for (const Slot& slot : part.slots)
            if (!slot.picked && !trades_in(port.slots, slot.good)) port.slots.push_back(slot);
        std::vector<std::pair<Good, Cell>> ships = part.ships;  // where both ship a good, the first to where it did
        for (const auto& [good, to] : port.ships) {
            const auto same = std::ranges::find(ships, good, &std::pair<Good, Cell>::first);
            if (same != ships.end()) same->second = to;
            else ships.emplace_back(good, to);
        }
        port.ships = std::move(ships);
        for (const auto& [good, held] : part.store) add(port.store, good, held);
        for (const auto& [good, held] : part.landed) add(port.landed, good, held);
    }
    std::erase_if(port.ships, [&](const auto& one) { return is_gone(one.second); });
    for (auto& [at, other] : at_)
        for (auto& [good, to] : other.ships)
            if (is_gone(to)) to = cell;
    draw(port.slots, made_near(cell), dice, "HIGH_TIERS", true, boards_);
    at_.emplace_back(cell, std::move(port));
}

void Ports::draw_new() const {
    follow();
    if (all_drawn_ == version_) return;
    all_drawn_ = version_;
    std::vector<Cell> standing;
    for (const Cell cell : built_.cells())
        if (kind_at(cell) && std::ranges::find(at_, cell, &std::pair<Cell, Port>::first) == at_.end()) standing.push_back(cell);
    std::ranges::sort(standing);
    for (const Cell cell : standing) at_.emplace_back(cell, Port()).second.slots = drawn(*kind_at(cell), cell, made_near(cell));
}

}  // namespace rail
