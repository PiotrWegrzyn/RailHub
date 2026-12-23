#include "recipes.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>

#include "events.hpp"

namespace rail {

namespace {

// The most units of a good a formula counts looking for whole amounts of every input, and how many it
// counts where no number that small gives them.
constexpr int MOST_BATCH = 20, ROUND_BATCH = 10;

using Taking = std::vector<std::pair<double, Need>>;

int batch_of(const std::vector<double>& amounts) {
    const auto comes_out_whole = [&](int units) {
        return std::ranges::all_of(amounts, [&](double amount) {
            const double whole = std::round(units * amount);
            return whole >= 1 && std::abs(units * amount - whole) < 1e-3;
        });
    };
    for (int units = 1; units <= MOST_BATCH; ++units)
        if (comes_out_whole(units)) return units;
    return ROUND_BATCH;
}

// "+25%", to a tenth where it is not whole.
std::string more_by(double share) {
    const double value = share * 100;
    char text[32];
    std::snprintf(text, sizeof text, std::abs(value - std::round(value)) < 0.05 ? "%+.0f%%" : "%+.1f%%", value);
    return text;
}

std::string times_as_much(double times) {
    char text[32];
    std::snprintf(text, sizeof text, "%g", times);
    return text;
}

}  // namespace

std::vector<const Recipe*> recipe_chain(BuildingKind kind) {
    std::vector<const Recipe*> chain;
    for (const Recipe* one = recipe_of(kind); one != nullptr; one = one->other.get()) chain.insert(chain.begin(), one);
    return chain;
}

List recipe_formulas(BuildingKind kind, const Kinds& kinds, const Boards& boards, int year) {
    const Amounts<Need>& open_now = kinds.of(kind, year).boosts;
    List found;
    for (const Recipe* recipe : recipe_chain(kind)) {
        const double made = boards.of_year(year).make_factor(recipe->makes);
        const auto for_a_unit = [&](Need need, double amount) { return amount * rise_of(boards, kind, need, year) / made; };
        Amounts<Need> inputs, bonuses;
        for (const auto& [need, amount] : recipe->inputs(boards, year)) inputs.emplace_back(need, for_a_unit(need, amount));
        for (const auto& [need, amount] : recipe->boosts)
            if (find(open_now, need) != nullptr) bonuses.emplace_back(need, for_a_unit(need, amount));
        if (inputs.empty()) continue;

        std::vector<double> amounts;
        for (const auto& [need, amount] : inputs) amounts.push_back(amount);
        for (const auto& [good, share] : recipe->also) amounts.push_back(share);
        const int units = batch_of(amounts);
        Taking taken;
        for (const auto& [need, amount] : inputs) taken.emplace_back(units * amount, need);

        List formulas;
        const auto write = [&](const Taking& takes, double times, std::string note, bool coming = false) {
            List outputs;
            outputs.push_back(List{units * times, name_of(recipe->makes)});
            for (const auto& [good, share] : recipe->also) outputs.push_back(List{units * times * share, name_of(good)});
            formulas.push_back(Dict{{"inputs", listed(takes, [](const auto& one) { return List{one.first, name_of(one.second)}; })},
                                    {"outputs", std::move(outputs)},
                                    {"note", std::move(note)},
                                    {"coming", coming}});
        };
        write(taken, 1.0, "");
        const std::vector<Swap> open_swaps = kinds.swaps(kind, *recipe, year);
        for (const Swap& swap : recipe->swaps) {
            if (find(inputs, swap.instead_of) == nullptr) continue;
            Taking instead = taken;
            for (auto& [amount, need] : instead)
                if (need == swap.instead_of) need = swap.need;
            const bool open = std::ranges::find(open_swaps, swap.need, &Swap::need) != open_swaps.end();
            const std::string note = name_of(swap.need) + " instead of " + name_of(swap.instead_of);
            write(instead, swap.times, open ? note : note + ", from " + opened_from(kind, swap.need), !open);
        }
        Taking every = taken;
        int more = 0;
        for (const auto& [need, amount] : bonuses) more += find(recipe->takes_more, need) == nullptr;
        for (const auto& [need, amount] : bonuses) {
            Taking with = taken;
            with.emplace_back(units * amount, need);
            if (const double* room = find(recipe->takes_more, need)) {
                write(with, 1.0, "bonus: takes in up to " + times_as_much(1 + *room) + " times as much a month");
                continue;
            }
            every.emplace_back(units * amount, need);
            const double share = recipe->boost_most / more;
            write(with, 1.0 + share, "bonus: " + more_by(share));
        }
        if (more > 1) write(every, 1.0 + recipe->boost_most, "bonus: " + more_by(recipe->boost_most));
        found.push_back(std::move(formulas));
    }
    return found;
}

}  // namespace rail
