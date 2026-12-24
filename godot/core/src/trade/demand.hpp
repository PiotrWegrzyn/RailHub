// What the buildings around a station want of it this month, and how much of that is left
// (railroads.sim.demand). Demand is kept by need; that for passengers and mail lasts three months.
#pragma once

#include <optional>
#include <utility>
#include <vector>

#include "../money/boards.hpp"
#include "store.hpp"

namespace rail {

using Needs = By<Need, double>;

struct Wanted {
    double capacity = 0.0;
    double left = 0.0;
    double met() const { return capacity - left; }
    double share() const { return capacity > 0 ? left / capacity : 0.0; }
};

const std::vector<Need>& needs_met(Good good);  // whatever the year

class StationDemand {
public:
    explicit StationDemand(const Boards& boards) : boards_(&boards) {}
    StationDemand(const Boards& boards, const Value& read);
    Value value() const;

    Needs capacity;
    int year = 0;  // which decides the needs a good no longer meets

    Wanted record(Need need) const;
    std::vector<Need> meets(Good good) const;
    double monthly_want(Good good) const;  // of a good the buildings around could use in a month
    // What is left wanted of a need, and of a good, a month: over the last quarter on average.
    double usually_short(Need need) const;
    double usual_want(Good good) const;
    double short_of(Need need, int months) const;
    std::pair<double, double> wanted_by(Good good) const;  // the homes, and all other buildings
    double homes_share(Need need) const { return homes_[need]; }
    // What was left wanted as last month ended, if it was counted then.
    std::optional<double> last_short(Need need) const;
    double sent(Need need) const { return fresh_[need]; }  // of travellers, by the buildings around a month

    // Passengers or mail getting off: how many of them each need still wanted.
    std::vector<std::pair<Need, double>> take_in(Good good, double amount);
    // What each load of travellers would earn if it got off now, one after another.
    std::vector<double> worth(const std::vector<std::pair<Good, double>>& cargo) const;
    void use(Need need, double amount) { used_[need] += amount; }

    void turn_month(const Needs& capacity, const Needs& homes);
    // Counted anew within a month, as its reach grows.
    void count_again(const Needs& wanted);

private:
    const Boards* boards_;
    Needs used_;
    std::vector<By<Need, Wanted>> months_;  // as each of the last ended, the latest last
    std::vector<Needs> backlog_;            // of travellers wanted in the months before, the oldest first
    Needs fresh_;                           // of them, new this month
    Needs homes_;                           // the share of each need the homes around want
};

Dict as_dict(const Needs& needs);

}  // namespace rail
