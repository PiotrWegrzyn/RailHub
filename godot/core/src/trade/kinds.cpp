#include "kinds.hpp"

#include <algorithm>
#include <set>

#include "../money/goods.hpp"
#include "../tables.hpp"
#include "events.hpp"

namespace rail {

namespace {

const Value& rule(const char* constant) { return table("goods", constant); }

template <class Key>
Amounts<Key> amounts(const Value& read) {
    Amounts<Key> found;
    for (const auto& [name, amount] : read.dict()) found.emplace_back(named<Key>(name), amount.real());
    return found;
}

template <class T>
using ByKind = By<BuildingKind, T>;

template <class E>
By<E, bool> marks(const Value& read) {
    By<E, bool> found(false);
    for (const E one : names_in<E>(read)) found[one] = true;
    return found;
}

// A table keyed "kind|need", as needs by kind.
ByKind<Amounts<Need>> by_kind_and_need(const Value& read) {
    ByKind<Amounts<Need>> found;
    for (const auto& [key, amount] : read.dict()) {
        const auto bar = key.find('|');
        found[named<BuildingKind>(key.substr(0, bar))].emplace_back(named<Need>(key.substr(bar + 1)), amount.real());
    }
    return found;
}

Recipe read_recipe(const Value& read) {
    Recipe found;
    found.makes = named<Good>(read["makes"].text());
    found.most = read["most"].real();
    found.per_unit = amounts<Need>(read["per_unit"]);
    found.boosts = amounts<Need>(read["boosts"]);
    for (const auto& [name, both] : read["swaps"].dict())
        found.swaps.push_back({named<Need>(name), named<Need>(both[0].text()), both[1].real()});
    found.boost_most = read["boost_most"].real();
    found.takes_more = amounts<Need>(read["takes_more"]);
    found.also = amounts<Good>(read["also"]);
    if (read["other"]) found.other = std::make_unique<Recipe>(read_recipe(read["other"]));
    return found;
}

const ByKind<Amounts<Good>>& all_makes() {
    static const ByKind<Amounts<Good>> MAKES(rule("MAKES"), {}, amounts<Good>);
    return MAKES;
}

const ByKind<Amounts<Need>>& all_needs() {
    static const ByKind<Amounts<Need>> NEEDS(rule("NEEDS"), {}, amounts<Need>);
    return NEEDS;
}

template <class Keep>
Amounts<Need> only(const Amounts<Need>& needs, Keep keep) {
    Amounts<Need> found;
    for (const auto& one : needs)
        if (keep(one.first)) found.push_back(one);
    return found;
}

bool lists(const std::vector<Need>& needs, Need need) { return std::ranges::find(needs, need) != needs.end(); }

}  // namespace

Amounts<Need> Recipe::inputs(const Boards& boards, int year) const {
    return only(per_unit, [&](Need need) { return boards.need_exists(need, year); });
}

bool Recipe::ever_takes(Need need) const {
    return find(per_unit, need) != nullptr || find(boosts, need) != nullptr ||
           std::ranges::find(swaps, need, &Swap::need) != swaps.end() || (other != nullptr && other->ever_takes(need));
}

const Recipe* recipe_of(BuildingKind kind) {
    static const auto RECIPES = [] {
        ByKind<std::unique_ptr<Recipe>> found;
        for (const auto& [name, read] : rule("RECIPES").dict())
            found[named<BuildingKind>(name)] = std::make_unique<Recipe>(read_recipe(read));
        return found;
    }();
    return RECIPES[kind].get();
}

bool is_port(BuildingKind kind) {
    static const auto PORTS = marks<BuildingKind>(table("constructions", "PORT_KINDS"));
    return PORTS[kind];
}

bool is_miracle(BuildingKind kind) {
    static const auto MIRACLES = marks<BuildingKind>(rule("MIRACLES"));
    return MIRACLES[kind];
}

bool makes_goods(BuildingKind kind) {
    static const auto MAKERS = [] {
        ByKind<bool> found(false);
        for (const auto& [name, makes] : rule("MAKES").dict()) found[named<BuildingKind>(name)] = true;
        return found;
    }();
    return MAKERS[kind];
}

const KindYear& Kinds::of(BuildingKind kind, int year) const {
    std::optional<KindYear>& found = years_[year][kind];
    if (!found) found = worked_out(kind, year);
    return *found;
}

bool Kinds::need_open(BuildingKind kind, Need need, int year) const {
    return need_year(kind, need) <= year && boards_.need_exists(need, year) && boards_.takes(kind, need, year);
}

std::vector<Swap> Kinds::swaps(BuildingKind kind, const Recipe& recipe, int year) const {
    std::vector<Swap> found;
    for (const Swap& swap : recipe.swaps)
        if (find(recipe.per_unit, swap.instead_of) != nullptr && boards_.need_exists(swap.instead_of, year) &&
            boards_.need_exists(swap.need, year) && need_open(kind, swap.need, year))
            found.push_back(swap);
    return found;
}

std::vector<Need> Kinds::takes(BuildingKind kind, const Recipe& recipe, int year) const {
    std::vector<Need> found;
    const auto take = [&](Need need) {
        if (!lists(found, need)) found.push_back(need);
    };
    for (const auto& [need, amount] : recipe.inputs(boards_, year)) take(need);
    for (const Swap& swap : swaps(kind, recipe, year)) take(swap.need);
    if (recipe.other != nullptr)
        for (const Need need : takes(kind, *recipe.other, year)) take(need);
    return found;
}

Making Kinds::making(BuildingKind kind, const Recipe& recipe, const KindYear& rules, int year) const {
    const YearBoards& boards = boards_.of_year(year);
    const auto line_of = [&](const Recipe& one) {
        Making::Line line{one.makes, one.most, boards.make_factor(one.makes), one.inputs(boards_, year)};
        for (auto& [need, per_unit] : line.inputs) per_unit = per_unit * rise_of(boards_, kind, need, year) / line.made;
        return line;
    };
    Making found;
    found.line = line_of(recipe);
    if (recipe.other != nullptr) found.other = line_of(*recipe.other);
    for (const auto& [need, wanted] : rules.boosts) {
        const double per_unit = amount_of(recipe.boosts, need) * rise_of(boards_, kind, need, year) / found.line.made;
        const double* more = find(recipe.takes_more, need);
        (more == nullptr ? found.boosts : found.roomy).push_back({need, per_unit, more == nullptr ? 0.0 : *more});
    }
    found.boost_most = recipe.boost_most;
    found.swaps = rules.swaps;
    found.also = recipe.also;
    return found;
}

double Kinds::stock_of(BuildingKind kind, const Recipe& recipe, Need need, int year) const {
    static const double MONTHS = table("trade", "STOCK_MONTHS").real();
    const double rise = rise_of(boards_, kind, need, year);
    if (recipe.other != nullptr)
        if (const double* used = find(recipe.other->per_unit, need)) return MONTHS * recipe.other->most * *used * rise;
    if (const double* used = find(recipe.boosts, need)) return MONTHS * recipe.most * *used * rise;
    double more = 0.0;
    for (const auto& [boost, share] : recipe.takes_more) more += share;
    const auto swap = std::ranges::find(recipe.swaps, need, &Swap::need);
    const double used = amount_of(recipe.per_unit, swap == recipe.swaps.end() ? need : swap->instead_of);
    return MONTHS * recipe.most * (1.0 + more) * used * rise;
}

KindYear Kinds::worked_out(BuildingKind kind, int year) const {
    static const auto GOOD_YEARS = [] {
        std::vector<std::pair<std::pair<BuildingKind, Good>, int>> found;
        for (const auto& [key, from] : rule("KIND_GOOD_YEARS").dict()) {
            const auto bar = key.find('|');
            found.push_back({{named<BuildingKind>(key.substr(0, bar)), named<Good>(key.substr(bar + 1))},
                             static_cast<int>(from.integer())});
        }
        return found;
    }();
    static const auto BONUS_NEEDS = marks<Need>(rule("BONUS_NEEDS"));
    static const auto LAND_BOOSTS = By<Need, double>(rule("LAND_BOOST_MOST"), 0.0, [](const Value& v) { return v.real(); });
    static const auto KIND_BOOSTS = by_kind_and_need(rule("KIND_BOOST_MOST"));
    static const auto PARTS = by_kind_and_need(rule("BONUS_PART"));
    static const ByKind<Amounts<Need>> WORKS_BONUSES(rule("WORKS_BONUSES"), {}, amounts<Need>);
    static const ByKind<Amounts<Need>> MUSTS(rule("HOME_MUSTS"), {}, amounts<Need>);
    static const ByKind<std::vector<Need>> MORE_BONUSES(rule("KIND_BONUSES"), {}, names_in<Need>);
    static const ByKind<std::vector<Need>> RANKS(rule("NEED_RANKS"), {}, names_in<Need>);
    static const std::vector<double> RANK_WEIGHTS = [] {
        std::vector<double> found;
        for (const Value& one : rule("RANK_WEIGHTS").list()) found.push_back(one.real());
        return found;
    }();
    static const double REST = rule("RANK_WEIGHT_REST").real();

    KindYear found;
    for (const auto& [good, amount] : all_makes()[kind]) {
        const bool open = std::ranges::all_of(GOOD_YEARS, [&](const auto& one) {
            return one.first != std::pair(kind, good) || one.second <= year;
        });
        if (open && boards_.good_exists(good, year))
            found.makes.emplace_back(good, amount * (is_miracle(kind) ? 1.0 : make_factor(boards_, good, year)));
    }

    const Amounts<Need> added = added_needs(kind, year);
    const auto needs_in = [&](bool east) {
        Amounts<Need> needs = only(all_needs()[kind], [&](Need need) { return need_open(kind, need, year); });
        for (const auto& one : added)
            if (find(needs, one.first) == nullptr) needs.push_back(one);
        for (auto& [need, amount] : needs) amount *= want_factor(boards_, kind, need, year, east);
        std::erase_if(needs, [](const auto& one) { return one.second <= 0; });
        return needs;
    };
    found.needs = needs_in(east_);
    // What boosts a building is the same in every part of the world.
    const Amounts<Need> plain = east_ ? needs_in(false) : found.needs;

    if (const Recipe* recipe = recipe_of(kind)) {
        for (const auto& [need, amount] : recipe->boosts)
            if (const double* wanted = find(plain, need)) found.boosts.emplace_back(need, *wanted);
        found.swaps = swaps(kind, *recipe, year);
        found.making = making(kind, *recipe, found, year);
        for (const Need need : all_of<Need>())
            if (recipe->ever_takes(need)) found.stock.emplace_back(need, stock_of(kind, *recipe, need, year));
    } else if ((makes_goods(kind) || is_port(kind)) && !is_miracle(kind)) {
        found.boosts = only(plain, [&](Need need) {
            return BONUS_NEEDS[need] || LAND_BOOSTS[need] != 0.0 || find(KIND_BOOSTS[kind], need) != nullptr ||
                   find(added, need) != nullptr;
        });
        static const double SHARED_MOST = rule("BOOST_MOST").real();
        const auto own_most = [&](Need need) {
            const double* own = find(KIND_BOOSTS[kind], need);
            return own != nullptr ? *own : LAND_BOOSTS[need];
        };
        const auto sharing = std::ranges::count_if(found.boosts, [&](const auto& one) { return own_most(one.first) == 0.0; });
        for (const auto& [need, wanted] : found.boosts)
            found.lifts.emplace_back(need, own_most(need) != 0.0 ? own_most(need) : SHARED_MOST / static_cast<double>(sharing));
    }

    if (!WORKS_BONUSES[kind].empty()) {
        found.bonus = only(found.needs, [&](Need need) { return find(WORKS_BONUSES[kind], need) != nullptr; });
    } else if (!MUSTS[kind].empty()) {
        found.bonus = only(found.needs, [&](Need need) { return find(MUSTS[kind], need) == nullptr; });
    } else {
        found.bonus = only(found.needs, [&](Need need) { return BONUS_NEEDS[need] || lists(MORE_BONUSES[kind], need); });
        if (makes_goods(kind) || is_port(kind) || found.bonus.size() == found.needs.size()) found.bonus.clear();
    }

    found.demands = only(found.needs, [&](Need need) {
        return find(found.bonus, need) == nullptr && find(found.boosts, need) == nullptr;
    });
    std::vector<Need> ranked;
    for (const Need need : RANKS[kind])
        if (find(found.demands, need) != nullptr) ranked.push_back(need);
    for (const auto& [need, amount] : found.demands)
        if (!lists(ranked, need)) ranked.push_back(need);
    for (std::size_t at = 0; at < ranked.size(); ++at)
        found.weights.emplace_back(ranked[at], at < RANK_WEIGHTS.size() ? RANK_WEIGHTS[at] : REST);

    for (const auto& [need, amount] : PARTS[kind])
        found.parts.emplace_back(need, amount * want_factor(boards_, kind, need, year, east_));
    if (const Recipe* recipe = recipe_of(kind)) {
        found.asks = takes(kind, *recipe, year);
        for (const auto* more : {&found.boosts, &found.bonus})
            for (const auto& [need, amount] : *more)
                if (!lists(found.asks, need)) found.asks.push_back(need);
    } else {
        for (const auto& [need, amount] : found.needs) found.asks.push_back(need);
    }
    return found;
}

}  // namespace rail
