#include "making.hpp"

#include <algorithm>

#include "../tables.hpp"
#include "amounts.hpp"

namespace rail {

namespace {

double divided(double part, double whole) { return whole > 0 ? part / whole : part; }

double& kept(Amounts<Need>& amounts, Need need) {
    const auto found = std::ranges::find(amounts, need, &std::pair<Need, double>::first);
    return found != amounts.end() ? found->second : amounts.emplace_back(need, 0.0).second;
}

double part_got(double received, double wanted) { return divided(std::min(received, wanted), wanted); }

}  // namespace

Made made_of(const Making& making, double count, const Stock& stock) {
    Made found;
    double base = count * making.line.most * making.line.made;
    double more = 0.0;
    std::vector<double> shares;
    for (const Making::Boost& boost : making.roomy) {
        shares.push_back(base > 0 ? std::min(stock[boost.need] / (base * boost.per_unit), 1.0) : 0.0);
        more += boost.more * shares.back();
    }
    double room = base * (1.0 + more);

    if (making.other) {
        const Making::Line& other = *making.other;
        const double most = count * other.most * other.made;
        double can = most;
        for (const auto& [need, per_unit] : other.inputs) can = std::min(can, stock[need] / per_unit);
        Amounts<Need> uses;
        for (const auto& [need, per_unit] : other.inputs) uses.emplace_back(need, can * per_unit);
        found.goods.emplace_back(other.makes, can);
        found.uses.emplace_back(other.makes, std::move(uses));
        const double left_of_month = 1.0 - divided(can, most);
        base *= left_of_month;
        room *= left_of_month;
    }

    const double extra = room - base;
    Amounts<Need> left, uses;
    for (const auto& [need, per_unit] : making.line.inputs) left.emplace_back(need, stock[need]);
    double can = 0.0;
    for (const Swap& swap : making.swaps) {
        double made = room;
        for (const auto& [need, per_unit] : making.line.inputs) {
            const double held = need == swap.instead_of ? stock[swap.need] : kept(left, need);
            made = std::min(made, held / (per_unit / swap.times));
        }
        for (const auto& [need, per_unit] : making.line.inputs) {
            const double taken = made * per_unit / swap.times;
            kept(uses, need == swap.instead_of ? swap.need : need) += taken;
            if (need != swap.instead_of) kept(left, need) -= taken;
        }
        can += made;
        room -= made;
    }
    double plain = room;
    for (const auto& [need, per_unit] : making.line.inputs) plain = std::min(plain, kept(left, need) / per_unit);
    for (const auto& [need, per_unit] : making.line.inputs) kept(uses, need) += plain * per_unit;
    can += plain;

    if (!making.roomy.empty()) {
        const double used = std::clamp(divided(can - base, extra), 0.0, 1.0);
        for (std::size_t at = 0; at < making.roomy.size(); ++at)
            kept(uses, making.roomy[at].need) = base * shares[at] * making.roomy[at].per_unit * used;
    }
    if (!making.boosts.empty()) {
        double boosted = 0.0;
        for (const Making::Boost& boost : making.boosts) {
            const double share = can > 0 ? std::min(stock[boost.need] / (can * boost.per_unit), 1.0) : 0.0;
            kept(uses, boost.need) = can * share * boost.per_unit;
            boosted += share;
        }
        can *= 1.0 + making.boost_most * boosted / static_cast<double>(making.boosts.size());
    }
    found.goods.emplace_back(making.line.makes, can);
    found.uses.emplace_back(making.line.makes, std::move(uses));
    for (const auto& [good, amount] : making.also) found.goods.emplace_back(good, can * amount);
    return found;
}

double lift_of(const KindYear& rules, Need boost, double got, double count) {
    const double wanted = count * amount_of(rules.boosts, boost);
    return wanted > 0 ? amount_of(rules.lifts, boost) * std::min(got / wanted, 1.0) : 0.0;
}

Fed fed_by(const KindYear& rules, BuildingKind kind, double count, const Stock& received, const Amounts<Need>& more) {
    static const double REST = table("goods", "RANK_WEIGHT_REST").real();
    Fed fed;
    double score = 0.0, weights = 0.0;
    const auto must = [&](Need need, double wanted, double got) {
        const double* ranked = find(rules.weights, need);
        const double weight = ranked != nullptr ? *ranked : REST;
        fed.needed += wanted;
        score += weight * part_got(got, wanted);
        if (wanted > 0) weights += weight;
    };
    for (const auto& [need, amount] : rules.needs) {
        const double wanted = count * (amount + amount_of(more, need));
        if (find(rules.bonus, need) != nullptr) {
            fed.bonus += part_got(received[need], wanted);
        } else if (!rules.making && find(rules.boosts, need) == nullptr) {
            const double* part = find(rules.parts, need);
            if (part == nullptr) {
                must(need, wanted, received[need]);
                continue;
            }
            const double spare = count * *part;
            fed.bonus += divided(std::clamp(received[need] - (wanted - spare), 0.0, spare), spare);
            must(need, wanted - spare, received[need]);
        }
    }
    for (const auto& [need, amount] : more)
        if (find(rules.needs, need) == nullptr) must(need, count * amount, received[need]);
    fed.got = fed.needed * divided(score, weights);
    if (is_miracle(kind)) return {fed.needed, fed.needed};
    if (hungers(kind) && received[Need::FOOD] <= EPSILON) fed.got = fed.bonus = 0.0;
    return fed;
}

double satisfaction_of(const Fed& fed, double gave, double could_make) {
    static const double A_BONUS = table("trade", "BONUS_PER_GOOD").real();
    const double wanted = fed.needed + could_make;
    return wanted > 0 ? (fed.got + gave) / wanted * (1.0 + A_BONUS * fed.bonus) : 1.0;
}

Satisfaction mood_of(double share) {
    static const double HALF = table("trade", "HALF_SATISFIED").real();
    if (share <= 0.0) return Satisfaction::UNSATISFIED;
    if (share < HALF) return Satisfaction::SHORT;
    return share >= 1.0 - EPSILON ? Satisfaction::THRIVING : Satisfaction::CONTENT;
}

bool hungers(BuildingKind kind) {
    static const By<BuildingKind, bool> HUNGERS = [] {
        By<BuildingKind, bool> found(false);
        for (const auto& [name, musts] : table("goods", "HOME_MUSTS").dict()) {
            const Value* needs = table("goods", "NEEDS").find(name);
            found[named<BuildingKind>(name)] = needs != nullptr && needs->find(name_of(Need::FOOD)) != nullptr;
        }
        return found;
    }();
    return HUNGERS[kind];
}

double work_made(BuildingKind kind) {
    static const By<BuildingKind, double> WORK_MADE(table("goods", "WORK_MADE"), 0.0, [](const Value& v) { return v.real(); });
    return WORK_MADE[kind];
}

}  // namespace rail
