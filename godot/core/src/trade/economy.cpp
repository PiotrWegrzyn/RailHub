#include "economy.hpp"

#include <algorithm>
#include <cmath>
#include <map>

#include "../building/building.hpp"
#include "../money/goods.hpp"
#include "../tables.hpp"
#include "amounts.hpp"
#include "events.hpp"
#include "points.hpp"

namespace rail {

namespace {

double divided(double part, double whole) { return whole > 0 ? part / whole : part; }

// Calls told(first, last) for the groups of each kind among some that lie kind by kind.
template <class Told>
void by_kind(const Market& market, const std::vector<int>& groups, Told told) {
    for (std::size_t first = 0; first < groups.size();) {
        std::size_t last = first;
        while (last < groups.size() && market.groups[groups[last]].kind == market.groups[groups[first]].kind) ++last;
        told(first, last);
        first = last;
    }
}

}  // namespace

void Economy::refresh(bool new_month) const {
    const bool laid_out = market_.lay_out(game_.built, kinds_, ports_, game_.module<Boards>().year(), new_month);
    if (!laid_out && shares_ == owners_.version()) return;
    shares_ = owners_.version();
    for (Group& group : market_.groups) {
        group.owned = group.first = 0.0;
        group.reserved = false;
    }
    for (const Owners::Place& place : owners_.places()) {
        Group* group = market_.find(place.first, place.second);
        if (group == nullptr || group->count == 0) continue;
        group->owned = std::min(static_cast<double>(owners_.owned(place)) / Shares::in_one() / group->count, 1.0);
        group->first = owners_.controls(place) ? 1.0 : group->owned;
        group->reserved = owners_.reserves(place);
    }
}

const Market& Economy::market() const {
    refresh(false);
    return market_;
}

const Market::Post& Economy::post(Cell station) const {
    refresh(false);
    return market_.post(station, game_.module<Works>().stations().reach(station), game_.built);
}

Market Economy::apart(const std::vector<Cell>& cells, const Ports& ports) const {
    refresh(false);
    return market_.apart(cells, game_.built, kinds_, ports);
}

void Economy::trade(std::vector<StationMonth>& stations) {
    refresh(true);
    for (StationMonth& one : stations) one.post = &post(one.station);
    MonthOfTrade month(market_, game_.module<Boards>(), stations);
    // Good by good for each need, in the order each was first handed out: of what works stock up on, the first
    // to come is used up last.
    std::vector<std::pair<Need, Good>> order;
    const auto turn_of = [&](const Handed& one) {
        const auto found = std::ranges::find(order, std::pair(one.need, one.good));
        if (found == order.end()) order.emplace_back(one.need, one.good);
        return found - order.begin();
    };
    for (const Handed& one : handed_) turn_of(one);
    std::ranges::stable_sort(handed_, {}, turn_of);
    for (const Handed& one : handed_) {
        const Slice here = market_.groups_at(game_.land.grid().cell(one.to));
        bool stocks = false;
        for (int g = here.first; g < here.last; ++g)
            if (const Want* want = market_.want_of(market_.groups[g], one.need)) stocks |= want->stocked;
        month.count(one.need, {one.good, one.from, one.to, static_cast<float>(one.amount)}, stocks);
    }
    handed_.clear();
    month.exchange();
    month.settle();
    went_ = std::move(month.went);
    went_.in_stock = sources_.all();
    sources_.after_month(std::move(month.came), [&](int cell, Need need) {
        const Slice here = market_.groups_at(game_.land.grid().cell(cell));
        double held = 0.0;
        for (int g = here.first; g < here.last; ++g)
            if (const Want* want = market_.want_of(market_.groups[g], need)) held += want->stock;
        return held;
    });
}

void Economy::look_round(const Market::Post& post, Need need, const std::vector<double>* had) {
    near_.clear();
    const std::vector<Market::Reached>& reached = post.near[need];
    for (std::size_t at = 0; at < reached.size(); ++at) {
        Near& near = near_.emplace_back(Near{reached[at].place, reached[at].away});
        const Slice here = market_.buyers[need][near.buyer].takers;
        double left = 1.0;
        if (had != nullptr) {
            double all = 0.0;
            for (int t = here.first; t < here.last; ++t) all += market_.wants[market_.takers[need][t]].wants_now();
            left = std::max(1.0 - divided((*had)[at], all), 0.0);
        }
        for (int t = here.first; t < here.last; ++t) {
            const Want& want = market_.wants[market_.takers[need][t]];
            const double wants = want.wants_now() * left;
            near.all += wants;
            near.must += std::max(wants - want.bonus, 0.0);
            near.mine += wants * market_.groups[want.group].first;
        }
        near.mine = std::min(near.mine, near.must);
    }
}

// The player's own buildings' musts first, then every must, then any bonus, each the nearest first.
double Economy::share_out(double amount) {
    double went = 0.0;
    for (const auto target : {&Near::mine, &Near::must, &Near::all})
        for (std::size_t first = 0; first < near_.size() && amount > EPSILON;) {
            std::size_t last = first;
            double asked = 0.0, gone = 0.0;
            const auto lacks = [&](const Near& one) {
                const double left = one.*target - one.got;
                return left > EPSILON ? left : 0.0;
            };
            for (; last < near_.size() && near_[last].away == near_[first].away; ++last) asked += lacks(near_[last]);
            for (std::size_t at = first; asked > 0 && at < last; ++at) {
                const double lacking = lacks(near_[at]);
                double sent = amount * (lacking / asked);
                sent *= std::min(1.0, lacking / std::max(sent, 1e-12));
                near_[at].got += sent;
                gone += sent;
            }
            amount -= gone;
            went += gone;
            first = last;
        }
    return went;
}

Amounts<Need> Economy::hand_out(Cell station, Good good, double amount) {
    const Boards& boards = game_.module<Boards>();
    const Market::Post& around = post(station);
    const int from = game_.land.grid().flat(station);
    Amounts<Need> found;
    for (const Need need : meets(good)) {
        if (amount <= 0) break;
        if (boards.dropped(need, good, boards.year())) continue;
        look_round(around, need, nullptr);
        const double went = std::min(share_out(amount), amount);
        if (went <= 0) continue;
        for (const Near& near : near_) {
            if (near.got <= 0) continue;
            const Market::Buyer& buyer = market_.buyers[need][near.buyer];
            const int to = market_.number(buyer.spot);
            const auto same = std::ranges::find_if(handed_, [&](const Handed& one) {
                return one.need == need && one.good == good && one.from == from && one.to == to;
            });
            if (same != handed_.end()) same->amount += near.got;
            else handed_.push_back({need, good, from, to, near.got});
            const double met = divided(near.got, near.all);
            for (int t = buyer.takers.first; t < buyer.takers.last; ++t) {
                Want& want = market_.wants[market_.takers[need][t]];
                const double took = want.wants_now() * met;
                want.taken += took;
                if (want.stocked) want.stock += took;
            }
        }
        found.emplace_back(need, went);
        amount -= went;
    }
    return found;
}

std::vector<double> Economy::would_take(Cell station, const std::vector<Load>& cargo) {
    const Boards& boards = game_.module<Boards>();
    const Market::Post& around = post(station);
    std::map<Need, std::vector<double>> had;
    std::vector<double> found;
    for (auto [good, amount] : cargo) {
        double taken = 0.0;
        for (const Need need : meets(good)) {
            if (amount <= EPSILON) break;
            if (around.near[need].empty() || boards.dropped(need, good, boards.year())) continue;
            const auto before = had.find(need);
            look_round(around, need, before == had.end() ? nullptr : &before->second);
            const double went = share_out(amount);
            amount -= went;
            taken += went;
            if (cargo.size() == 1) continue;
            std::vector<double>& all = had.try_emplace(need, near_.size(), 0.0).first->second;
            for (std::size_t at = 0; at < near_.size(); ++at) all[at] += near_[at].got;
        }
        found.push_back(taken);
    }
    return found;
}

// Of what works stock up on, no more than they have room for: one full of coal while it waits for iron ore
// wants none.
Needs Economy::needed(const Market& market, const Market::Post& post, bool homes) {
    Needs found;
    by_kind(market, post.groups, [&](std::size_t first, std::size_t last) {
        const Group& any = market.groups[post.groups[first]];
        if (homes && !is_home(any.kind)) return;
        std::map<Need, std::pair<double, double>> stocked;  // what they need in a month and have room for
        for (std::size_t at = first; at < last; ++at) {
            const Group& group = market.groups[post.groups[at]];
            for (int i = group.wants.first; i < group.wants.last; ++i) {
                const Want& want = market.wants[i];
                if (is_by_wire(want.need)) continue;
                if (!want.stocked) {
                    found[want.need] += want.month + want.more;
                    continue;
                }
                auto& [month, room] = stocked[want.need];
                month += want.month;
                room += std::max(want.most - want.stock, 0.0);
            }
        }
        for (const auto& [need, both] : stocked) found[need] += std::min(both.first, both.second);
    });
    return found;
}

Needs Economy::from_around(const Market::Post& post) const {
    Needs found;
    for (const int g : post.groups)
        for (int i = market_.groups[g].wants.first; i < market_.groups[g].wants.last; ++i)
            found[market_.wants[i].need] += market_.wants[i].local;
    return found;
}

std::array<Load, 2> Economy::travellers(const Market::Post& post, bool homes) const {
    static const double A_LETTER = table("station_trade", "MAIL_PER_PASSENGERS").real();
    const Boards& boards = game_.module<Boards>();
    double passengers = 0.0;
    by_kind(market_, post.groups, [&](std::size_t first, std::size_t last) {
        const BuildingKind kind = market_.groups[post.groups[first]].kind;
        if (homes && !is_home(kind)) return;
        double count = 0.0;
        for (std::size_t at = first; at < last; ++at) count += market_.groups[post.groups[at]].count;
        passengers += boarders_of(kind) * count;
    });
    return {Load(Good::PASSENGERS, passengers * travel_factor(boards, Good::PASSENGERS, boards.year())),
            Load(Good::MAIL, std::floor(passengers / A_LETTER) * travel_factor(boards, Good::MAIL, boards.year()))};
}

Goods Economy::most_made(const Market::Post& post) const {
    Goods found;
    for (const Good good : all_of<Good>()) {
        if (is_wired(good)) continue;
        for (const Market::Reached& one : post.far[good]) {
            const Slice here = market_.groups_on(market_.sellers[good][one.place].spot);
            for (int g = here.first; g < here.last; ++g)
                if (const Make* make = market_.make_of(market_.groups[g], good)) found[good] += make->could;
        }
    }
    return found;
}

}  // namespace rail
