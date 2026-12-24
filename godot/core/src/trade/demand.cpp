#include "demand.hpp"

#include <algorithm>

#include "../money/goods.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "amounts.hpp"

namespace rail {

namespace {

const std::vector<Need>& all_needs() {
    static const std::vector<Need> NEEDS = all_of<Need>();
    return NEEDS;
}

Needs needs_from(const Value& read) {
    return {read, 0.0, [](const Value& one) { return one.real(); }};
}

bool is_travellers(Need need) {
    static const auto NEEDS = [] {
        By<Need, bool> found(false);
        for (const Need one : names_in<Need>(table("demand", "TRAVELLER_NEEDS"))) found[one] = true;
        return found;
    }();
    return NEEDS[need];
}

}  // namespace

Dict as_dict(const Needs& needs) {
    Dict found;
    for (const Need need : all_needs())
        if (needs[need] != 0.0) found.set(name_of(need), needs[need]);
    return found;
}

const std::vector<Need>& needs_met(Good good) {
    static const By<Good, std::vector<Need>> NEEDS_MET(table("demand", "NEEDS_MET"), {}, names_in<Need>);
    return NEEDS_MET[good];
}

StationDemand::StationDemand(const Boards& boards, const Value& read)
    : capacity(needs_from(read["capacity"])),
      year(static_cast<int>(read["year"].integer())),
      boards_(&boards),
      used_(needs_from(read["used"])),
      fresh_(needs_from(read["fresh"])),
      homes_(needs_from(read["homes"])) {
    for (const Value& month : read["months"].list()) {
        By<Need, Wanted>& found = months_.emplace_back();
        for (const auto& [name, both] : month.dict()) found[named<Need>(name)] = {both[0].real(), both[1].real()};
    }
    for (const Value& month : read["backlog"].list()) backlog_.push_back(needs_from(month));
}

Value StationDemand::value() const {
    const auto month = [](const By<Need, Wanted>& ended) {
        Dict found;
        for (const Need need : all_needs())
            if (ended[need].capacity != 0.0) found.set(name_of(need), List{ended[need].capacity, ended[need].left});
        return found;
    };
    return Dict{{"capacity", as_dict(capacity)},
                {"used", as_dict(used_)},
                {"months", listed(months_, month)},
                {"backlog", listed(backlog_, [](const Needs& one) { return as_dict(one); })},
                {"fresh", as_dict(fresh_)},
                {"year", year},
                {"homes", as_dict(homes_)}};
}

Wanted StationDemand::record(Need need) const {
    return {capacity[need], std::max(0.0, capacity[need] - used_[need])};
}

std::vector<Need> StationDemand::meets(Good good) const {
    std::vector<Need> found = needs_met(good);
    if (year != 0) std::erase_if(found, [&](Need need) { return boards_->dropped(need, good, year); });
    return found;
}

double StationDemand::monthly_want(Good good) const {
    return sum_of(meets(good), [&](Need need) { return capacity[need]; });
}

double StationDemand::short_of(Need need, int months) const {
    const std::size_t counted = std::min(months_.size(), static_cast<std::size_t>(months));
    if (counted == 0) return 0.0;
    Sum total;
    for (std::size_t i = months_.size() - counted; i < months_.size(); ++i) total += months_[i][need].left;
    return total / static_cast<double>(counted);
}

std::optional<double> StationDemand::last_short(Need need) const {
    if (months_.empty() || months_.back()[need].capacity == 0.0) return std::nullopt;
    return months_.back()[need].left;
}

double StationDemand::usually_short(Need need) const {
    const bool counted = std::ranges::any_of(months_, [&](const auto& month) { return month[need].capacity != 0.0; });
    return counted ? short_of(need, quarter()) : capacity[need];
}

double StationDemand::usual_want(Good good) const {
    return sum_of(meets(good), [&](Need need) { return capacity[need] != 0.0 ? usually_short(need) : 0.0; });
}

std::pair<double, double> StationDemand::wanted_by(Good good) const {
    double homes = 0.0, others = 0.0;
    for (const Need need : meets(good)) {
        homes += capacity[need] * homes_[need];
        others += capacity[need] * (1.0 - homes_[need]);
    }
    return {homes, others};
}

std::vector<std::pair<Need, double>> StationDemand::take_in(Good good, double amount) {
    std::vector<Need> wanting;
    for (const Need need : needs_met(good))
        if (capacity[need] > 0) wanting.push_back(need);
    std::ranges::stable_sort(wanting, std::greater(), [&](Need need) { return record(need).left; });
    std::vector<std::pair<Need, double>> wanted;
    for (const Need need : wanting) {
        const double took = std::min(amount, record(need).left);
        if (took > 0) {
            use(need, took);
            wanted.emplace_back(need, took);
            amount -= took;
        }
        if (amount <= EPSILON) break;
    }
    return wanted;
}

std::vector<double> StationDemand::worth(const std::vector<std::pair<Good, double>>& cargo) const {
    StationDemand trial = *this;
    std::vector<double> found;
    for (const auto& [good, amount] : cargo)
        found.push_back(freight_of(good) * sum_of(trial.take_in(good, amount), [](const auto& one) { return one.second; }));
    return found;
}

void StationDemand::turn_month(const Needs& wanted, const Needs& homes) {
    static const auto MONTHS = static_cast<std::size_t>(table("demand", "TRAVELLER_MONTHS").integer());
    By<Need, Wanted> ended;
    for (const Need need : all_needs())
        if (capacity[need] != 0.0) ended[need] = record(need);
    months_.push_back(ended);
    if (static_cast<int>(months_.size()) > quarter()) months_.erase(months_.begin());
    std::vector<Needs> left = backlog_;
    left.push_back(fresh_);
    fresh_ = Needs();
    for (const Need need : all_needs()) {
        if (!is_travellers(need)) continue;
        double used = used_[need];
        for (Needs& month : left) {
            const double took = std::min(used, month[need]);
            used -= took;
            month[need] = month[need] - took > EPSILON ? month[need] - took : 0.0;
        }
        fresh_[need] = wanted[need];
    }
    if (left.size() > MONTHS - 1) left.erase(left.begin(), left.end() - static_cast<std::ptrdiff_t>(MONTHS - 1));
    backlog_ = std::move(left);
    homes_ = homes;
    count_again(wanted);
    used_ = Needs();
}

void StationDemand::count_again(const Needs& wanted) {
    capacity = wanted;
    for (const Needs& month : backlog_)
        for (const Need need : all_needs()) capacity[need] += month[need];
}

}  // namespace rail
