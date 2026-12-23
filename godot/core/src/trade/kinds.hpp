// What each kind of building makes, needs and is boosted by: the tables of railroads.sim.goods, and in
// a year as the boards and history change them (railroads.sim.yearly).
#pragma once

#include <map>
#include <memory>
#include <optional>
#include <utility>
#include <vector>

#include "../money/boards.hpp"

namespace rail {

// So much of each of some things, in the order of the tables.
template <class Key>
using Amounts = std::vector<std::pair<Key, double>>;

template <class Key>
const double* find(const Amounts<Key>& amounts, Key key) {
    for (const auto& [one, amount] : amounts)
        if (one == key) return &amount;
    return nullptr;
}
template <class Key>
double amount_of(const Amounts<Key>& amounts, Key key) {
    const double* found = find(amounts, key);
    return found == nullptr ? 0.0 : *found;
}

// An input that can stand in for another, with how many times as much every unit of the others then
// makes.
struct Swap {
    Need need, instead_of;
    double times;
};

struct Recipe {
    Good makes{};
    double most = 0.0;  // one building in a month
    Amounts<Need> per_unit, boosts;
    std::vector<Swap> swaps;
    double boost_most = 0.0;
    Amounts<Need> takes_more;
    Amounts<Good> also;  // what else each unit leaves over
    std::unique_ptr<Recipe> other;

    Amounts<Need> inputs(const Boards& boards, int year) const;  // for a unit, of the needs there are
    bool ever_takes(Need need) const;
};
const Recipe* recipe_of(BuildingKind kind);

bool is_port(BuildingKind kind);
bool is_miracle(BuildingKind kind);  // always makes all it can
bool makes_goods(BuildingKind kind);  // by the tables, whatever the year; ports by their own

// A kind of building in one year.
struct KindYear {
    Amounts<Good> makes;     // the most in a month
    Amounts<Need> needs;     // in a month, all of them
    Amounts<Need> demands;   // of those, what it must get to be satisfied
    Amounts<Need> bonus;     // and what only adds to that
    Amounts<Need> boosts;    // and what makes it make more
    Amounts<Need> weights;   // how much each it must get counts
    Amounts<Need> parts;     // how much of a need is only a bonus
    std::vector<Swap> swaps;  // of its recipe, open to it
};

class Kinds {
public:
    Kinds(const Boards& boards, bool east) : boards_(boards), east_(east) {}

    const KindYear& of(BuildingKind kind, int year) const;
    bool need_open(BuildingKind kind, Need need, int year) const;
    // Every input a kind takes by its recipe in a year, those standing in for others and those of
    // its other recipe too.
    std::vector<Need> takes(BuildingKind kind, const Recipe& recipe, int year) const;
    std::vector<Swap> swaps(BuildingKind kind, const Recipe& recipe, int year) const;
    bool east() const { return east_; }
    // Forgets what it worked out, as the boards turn.
    void forget() { years_.clear(); }

private:
    KindYear worked_out(BuildingKind kind, int year) const;

    const Boards& boards_;
    bool east_;
    mutable std::map<int, By<BuildingKind, std::optional<KindYear>>> years_;
};

}  // namespace rail
