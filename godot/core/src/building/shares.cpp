#include "shares.hpp"

#include <algorithm>

#include "../tables.hpp"

namespace rail {

void Shares::load(const Value& start) {
    for (const Value& one : start.list())
        held_[{named<BuildingKind>(one[0].text()), one[1].cell()}] = static_cast<int>(one[2].integer());
}

Value Shares::start() const {
    return listed(held_, [](const auto& one) {
        return Value(List{name_of(one.first.first), one.first.second, one.second});
    });
}

int Shares::in_one() {
    static const int found = static_cast<int>(table("ownership", "SHARES").integer());
    return found;
}

int Shares::count(Cell cell, BuildingKind kind) const {
    int found = 0;
    for (const Construction& one : built_.at(cell))
        if (const auto* building = std::get_if<Building>(&one)) found += building->kind == kind;
    return found;
}

int Shares::of(Cell cell, BuildingKind kind) const {
    const auto found = held_.find({kind, cell});
    return found == held_.end() ? 0 : found->second;
}

int Shares::lose(Cell cell, BuildingKind kind, int gone) {
    const auto found = held_.find({kind, cell});
    if (found == held_.end()) return 0;
    const int left = in_one() * std::max(0, count(cell, kind) - gone);
    const int lost = std::max(0, found->second - left);
    found->second -= lost;
    if (when_lost) when_lost(cell, kind, found->second);
    if (found->second == 0) held_.erase(found);
    return lost;
}

void Shares::own(Cell cell, BuildingKind kind, int shares) {
    const int held = of(cell, kind);
    const int added = std::max(0, std::min(shares, in_one() * count(cell, kind) - held));
    if (added > 0) held_[{kind, cell}] = held + added;
}

void Shares::sell(Cell cell, BuildingKind kind, int shares) {
    const auto found = held_.find({kind, cell});
    if (found == held_.end()) return;
    found->second -= shares;
    if (found->second <= 0) held_.erase(found);
}

std::vector<std::pair<BuildingKind, Cell>> Shares::places() const {
    std::vector<std::pair<BuildingKind, Cell>> found;
    for (const auto& [place, shares] : held_) found.push_back(place);
    return found;
}

}  // namespace rail
