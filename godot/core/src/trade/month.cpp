#include "month.hpp"

#include <algorithm>
#include <cmath>
#include <variant>

#include "../money/goods.hpp"
#include "../tables.hpp"
#include "amounts.hpp"

namespace rail {

namespace {

constexpr double INFINITE = std::numeric_limits<double>::infinity();

using Step = std::variant<Need, BuildingKind>;

// The month's trade a step at a time: a need is served, or a kind of works makes what it can.
const std::vector<Step>& pipeline() {
    static const std::vector<Step> STEPS = [] {
        std::vector<Step> found;
        const Value& needs = table("goods", "FITS");
        for (const Value& one : table("goods", "PIPELINE").list()) {
            if (needs.find(one.text()) != nullptr) found.emplace_back(named<Need>(one.text()));
            else found.emplace_back(named<BuildingKind>(one.text()));
        }
        return found;
    }();
    return STEPS;
}

// The most of a seller's month a buyer can take, by how many cells away it is.
const std::vector<double>& shares_of(bool wired) {
    static const auto read = [](const char* constant) {
        std::vector<double> found;
        for (const Value& one : table("reach", constant).list()) found.push_back(one.real());
        return found;
    };
    static const std::vector<double> SHARES = read("REACH_SHARES"), WIRED_SHARES = read("WIRED_SHARES");
    return wired ? WIRED_SHARES : SHARES;
}

double work_made(BuildingKind kind) {
    static const By<BuildingKind, double> WORK_MADE(table("goods", "WORK_MADE"), 0.0, [](const Value& v) { return v.real(); });
    return WORK_MADE[kind];
}

double ratio(double part, double whole) { return whole > 0 ? part / whole : 0.0; }

// The part of what reached a cell that went to the player's own buildings there, by how short everyone
// still was.
double shared(double given, double mine, double shorts) { return given * ratio(std::max(mine, 0.0), shorts); }

int size_of(const auto& list) { return static_cast<int>(list.size()); }

}  // namespace

int Sharing::share(std::vector<Pair>& pairs, std::vector<double>& left, std::vector<double>& wants) {
    if (asked_.size() < left.size()) {
        asked_.resize(left.size());
        gone_.resize(left.size());
    }
    if (came_.size() < wants.size()) {
        arriving_.resize(wants.size());
        came_.resize(wants.size());
    }
    for (const Pair& one : pairs) asked_[one.seller] += wants[one.buyer];
    for (Pair& one : pairs) {
        one.sent = std::min(left[one.seller] * (wants[one.buyer] / asked_[one.seller]), one.most);
        arriving_[one.buyer] += one.sent;
    }
    for (Pair& one : pairs) {
        one.sent *= std::min(1.0, wants[one.buyer] / std::max(arriving_[one.buyer], 1e-12));
        gone_[one.seller] += one.sent;
        came_[one.buyer] += one.sent;
    }
    int filled = 0;
    for (const Pair& one : pairs) {
        left[one.seller] -= gone_[one.seller];
        if (came_[one.buyer] > 0) {
            wants[one.buyer] -= came_[one.buyer];
            filled += wants[one.buyer] <= EPSILON;
        }
        gone_[one.seller] = asked_[one.seller] = came_[one.buyer] = arriving_[one.buyer] = 0.0;
    }
    return filled;
}

MonthOfTrade::MonthOfTrade(Market& market, const Boards& boards, std::vector<StationMonth>& stations)
    : market_(market),
      boards_(boards),
      stations_(stations),
      uses_(market.groups.size()),
      any_owned_(false),
      buyer_on_(static_cast<std::size_t>(market.spots()), -1),
      seller_on_(static_cast<std::size_t>(market.spots()), -1) {}

int MonthOfTrade::number(int spot) const { return market_.number(spot); }

void MonthOfTrade::count(Need need, const Sent& sent, bool stocks) {
    went.from_stations.push_back(sent);
    if (stocks) came.push_back({need, *sent.good, sent.from, sent.to, sent.amount});
}

void MonthOfTrade::exchange() {
    begin();
    for (const Step& step : pipeline()) {
        if (const auto* kind = std::get_if<BuildingKind>(&step)) produce(*kind);
        else serve(std::get<Need>(step));
    }
    for (const Good good : all_of<Good>()) gather_owned(good);
    for (const Good good : all_of<Good>()) gather(good);
}

// What lives off the land, and ports, offer all they make at once.
void MonthOfTrade::begin() {
    for (const Good good : all_of<Good>())
        for (Market::Seller& seller : market_.sellers[good]) seller.offered = seller.sold = 0.0;
    for (const Group& group : market_.groups) {
        any_first_ |= group.first > 0;
        for (int i = group.wants.first; i < group.wants.last; ++i) {
            Want& want = market_.wants[i];
            if (want.stocked) want.stock = std::min(want.stock, want.most);
            want.got = want.local = want.wanted = 0.0;
        }
        for (int i = group.makes.first; i < group.makes.last; ++i) {
            Make& make = market_.makes[i];
            make.offered = make.given = make.sent = make.mine = 0.0;
            if (group.owned > 0) any_owned_[make.good] = true;
            if (!group.rules->making) offer(make, make.most);
        }
    }
}

void MonthOfTrade::offer(Make& make, double amount) {
    make.offered += amount;
    make.mine += amount * market_.groups[make.group].owned;
    market_.sellers[make.good][make.seller].offered += amount;
}

void MonthOfTrade::produce(BuildingKind kind) {
    for (const int at : market_.of_kind[kind]) {
        const Group& group = market_.groups[at];
        for (int i = group.wants.first; i < group.wants.last; ++i) scratch_[market_.wants[i].need] = market_.wants[i].stock;
        Made made = made_of(*group.rules->making, group.count, scratch_);
        for (const auto& [good, amount] : made.goods) offer(*market_.make_of(group, good), amount);
        uses_[at] = std::move(made.uses);
        for (int i = group.wants.first; i < group.wants.last; ++i) scratch_[market_.wants[i].need] = 0.0;
    }
}

// Lets the goods meeting a need reach those wanting it, the most valuable first: what buildings hand out
// on their own, then what stations hold, the player's own buildings first. What some take only as a
// bonus waits until everyone has had what they must.
void MonthOfTrade::serve(Need need) {
    const std::vector<Market::Buyer>& buyers = market_.buyers[need];
    if (buyers.empty()) return;
    const std::vector<int>& takers = market_.takers[need];
    const std::size_t count = buyers.size();
    asked_.resize(takers.size());
    for (auto* each : {&all_, &musts_, &received_, &local_, &mine_all_, &mine_musts_, &mine_, &wants_}) each->assign(count, 0.0);
    bool bonus = false, first = false;
    for (std::size_t b = 0; b < count; ++b)
        for (int t = buyers[b].takers.first; t < buyers[b].takers.last; ++t) {
            const Want& want = market_.wants[takers[t]];
            const double asked = want.wants(), must = std::max(asked - want.bonus, 0.0);
            asked_[t] = asked;
            all_[b] += asked;
            musts_[b] += must;
            bonus |= want.bonus > 0;
            const double share = any_first_ ? market_.groups[want.group].first : 0.0;
            if (share > 0) {
                first = true;
                mine_all_[b] += asked * share;
                mine_musts_[b] += must * share;
            }
        }
    const std::vector<Good> goods = boards_.handed_out(need, boards_.year());
    std::vector<Passed> passed(goods.size());
    for (std::size_t b = 0; b < count; ++b) buyer_on_[buyers[b].spot] = static_cast<int>(b);
    for (const bool only_musts : {true, false}) {
        if (only_musts && !bonus) continue;
        const std::vector<double>& target = only_musts ? musts_ : all_;
        const std::vector<double>& mine_target = only_musts ? mine_musts_ : mine_all_;
        const auto want_again = [&] {
            wanting_ = 0;
            for (std::size_t b = 0; b < count; ++b) {
                wants_[b] = target[b] - received_[b];
                wanting_ += wants_[b] > EPSILON;
            }
        };
        want_again();
        for (std::size_t at = 0; at < goods.size(); ++at) sell_around(need, goods[at], passed[at], only_musts);
        for (std::size_t b = 0; b < count; ++b) {
            const double now = target[b] - wants_[b], came_now = now - received_[b];
            local_[b] += came_now;
            if (first) mine_[b] += shared(came_now, mine_target[b] - mine_[b], target[b] - received_[b]);
            received_[b] = now;
        }
        if (!holds_any(goods)) continue;
        if (first) {
            for (std::size_t b = 0; b < count; ++b) wants_[b] = mine_target[b] - mine_[b];
            before_ = wants_;
            for (const Good good : goods) hand_out(need, good);
            for (std::size_t b = 0; b < count; ++b) {
                mine_[b] += before_[b] - wants_[b];
                received_[b] += before_[b] - wants_[b];
            }
        }
        want_again();
        for (const Good good : goods) hand_out(need, good);
        for (std::size_t b = 0; b < count; ++b) {
            const double now = target[b] - wants_[b];
            if (first) mine_[b] += shared(now - received_[b], mine_target[b] - mine_[b], target[b] - received_[b]);
            received_[b] = now;
        }
    }
    for (const Market::Buyer& buyer : buyers) buyer_on_[buyer.spot] = -1;
    split(need, first);
}

// Shares what reached each cell among its groups by how much each asked for; what lives off the land
// makes more at once for what boosts it.
void MonthOfTrade::split(Need need, bool first) {
    const std::vector<Market::Buyer>& buyers = market_.buyers[need];
    const std::vector<int>& takers = market_.takers[need];
    for (std::size_t b = 0; b < buyers.size(); ++b) {
        const double mine_met = ratio(mine_[b], mine_all_[b]), rest_met = ratio(received_[b] - mine_[b], all_[b] - mine_all_[b]);
        double wanted = 0.0;
        for (int t = buyers[b].takers.first; t < buyers[b].takers.last; ++t) {
            Want& want = market_.wants[takers[t]];
            if (!want.asks) continue;
            const Group& group = market_.groups[want.group];
            const double share = first ? group.first : 0.0;
            const double got = mine_met * asked_[t] * share + rest_met * asked_[t] * (1.0 - share);
            want.got = got + want.taken;
            want.wanted = want.month + want.more;
            wanted += want.wanted;
            if (want.stocked) {
                want.stock += got;
            } else if (!group.rules->lifts.empty()) {
                const double lift = lift_of(*group.rules, need, want.got, group.count);
                if (lift > 0)
                    for (int i = group.makes.first; i < group.makes.last; ++i) offer(market_.makes[i], market_.makes[i].most * lift);
            }
        }
        for (int t = buyers[b].takers.first; t < buyers[b].takers.last; ++t) {
            Want& want = market_.wants[takers[t]];
            if (!want.asks) continue;
            want.local = wanted > 0 ? local_[b] * want.wanted / wanted : local_[b];
            if (wanted <= 0) break;
        }
    }
}

// Lets the cells with goods to spare hand them out to those around still wanting any, each taking at most
// its share of a seller's month; `again` there will be more to want of the same later.
void MonthOfTrade::sell_around(Need need, Good good, Passed& passed, bool again) {
    gather_owned(good);
    std::vector<Market::Seller>& sellers = market_.sellers[good];
    if (sellers.empty() || wanting_ == 0) return;
    left_.resize(sellers.size());
    month_.resize(sellers.size());
    seller_spots_.resize(sellers.size());
    selling_.clear();
    for (std::size_t s = 0; s < sellers.size(); ++s) {
        left_[s] = std::max(sellers[s].offered - sellers[s].sold, 0.0);
        month_[s] = sellers[s].offered;
        seller_spots_[s] = sellers[s].spot;
        if (left_[s] > EPSILON) selling_.push_back(static_cast<int>(s));
    }
    if (selling_.empty()) return;
    before_ = left_;
    walk(shares_of(is_wired(good)), need, good, again || !passed.pairs.empty() ? &passed : nullptr);
    for (std::size_t s = 0; s < sellers.size(); ++s)
        if (left_[s] != before_[s]) sellers[s].sold += before_[s] - left_[s];
}

// Looks for the pairs of sellers and buyers near each other from the side with fewer of them, ring by
// ring, and shares out what the sellers have left.
void MonthOfTrade::walk(const std::vector<double>& shares, Need need, std::optional<Good> good, Passed* passed) {
    const std::vector<Market::Buyer>& buyers = market_.buyers[need];
    const bool known = passed != nullptr && !passed->pairs.empty();
    const bool by_sellers = known ? passed->by_sellers : size_of(selling_) <= wanting_;
    if (passed != nullptr) passed->by_sellers = by_sellers;
    walkers_.clear();
    if (by_sellers) {
        for (const int s : selling_) walkers_.push_back({s, seller_spots_[s], market_.steps(seller_spots_[s]).data()});
    } else {
        for (std::size_t b = 0; b < buyers.size(); ++b)
            if (wants_[b] > EPSILON) walkers_.push_back({static_cast<int>(b), buyers[b].spot, market_.steps(buyers[b].spot).data()});
        for (const int s : selling_) seller_on_[seller_spots_[s]] = s;
    }
    const std::vector<int> marked = by_sellers ? std::vector<int>() : selling_;
    const std::vector<int>& others = by_sellers ? buyer_on_ : seller_on_;
    const std::vector<double>& having = by_sellers ? left_ : wants_;
    const std::vector<double>& other_having = by_sellers ? wants_ : left_;
    std::vector<Passed::Pair> earlier;
    if (known) earlier.swap(passed->pairs);
    std::size_t next = 0;
    const std::vector<int>& starts = market_.starts();
    for (std::size_t away = 0; away < shares.size() && wanting_ > 0 && !selling_.empty(); ++away) {
        std::erase_if(walkers_, [&](const Walker& one) { return having[one.place] <= EPSILON; });
        pairs_.clear();
        for (int step = starts[away]; step < starts[away + 1]; ++step)
            for (const Walker& one : walkers_) {
                const int other = others[one.spot + one.steps[step]];
                if (other < 0 || other_having[other] <= EPSILON) continue;
                const int seller = by_sellers ? one.place : other, buyer = by_sellers ? other : one.place;
                double most = month_[seller] * shares[away];
                if (known) {
                    while (next < earlier.size() && std::pair(earlier[next].step, earlier[next].walker) < std::pair(step, one.place)) ++next;
                    if (next < earlier.size() && earlier[next].step == step && earlier[next].walker == one.place)
                        most = std::max(most - earlier[next].amount, 0.0);
                }
                pairs_.push_back({seller, buyer, step, most, 0.0});
            }
        if (pairs_.empty()) continue;
        wanting_ -= sharing_.share(pairs_, left_, wants_);
        arrived_.clear();
        for (const Sharing::Pair& pair : pairs_) {
            if (pair.sent <= 0) continue;
            if (passed != nullptr) passed->pairs.push_back({pair.step, by_sellers ? pair.seller : pair.buyer, pair.sent});
            const int from = seller_spots_[pair.seller], to = buyers[pair.buyer].spot;
            const Sent sent = {good, number(from), number(to), static_cast<float>(pair.sent)};
            went.to_cells.push_back(sent);
            if (!buyers[pair.buyer].stocks) continue;
            const std::vector<int>& steps = market_.steps(from);
            const auto step = std::find(steps.begin() + starts[away], steps.begin() + starts[away + 1], to - from);
            arrived_.push_back({{step - steps.begin(), pair.seller}, {need, *good, sent.from, sent.to, sent.amount}});
        }
        if (!by_sellers) std::ranges::sort(arrived_, {}, &Arrived::place);
        for (const Arrived& one : arrived_) came.push_back(one.source);
        std::erase_if(selling_, [&](int s) { return left_[s] <= EPSILON; });
    }
    for (const int s : marked) seller_on_[seller_spots_[s]] = -1;
}

bool MonthOfTrade::holds_any(const std::vector<Good>& goods) const {
    return std::ranges::any_of(stations_, [&](const StationMonth& one) {
        return std::ranges::any_of(goods, [&](Good good) { return one.brought[good] > EPSILON; });
    });
}

// Lets the stations hand out what they hold of a good to those within their reach still wanting any, the
// nearest first.
void MonthOfTrade::hand_out(Need need, Good good) {
    bool any = false;
    left_.resize(stations_.size());
    for (std::size_t p = 0; p < stations_.size(); ++p) {
        left_[p] = stations_[p].brought[good];
        any |= left_[p] > EPSILON;
    }
    if (!any) return;
    const std::vector<Market::Buyer>& buyers = market_.buyers[need];
    next_.assign(stations_.size(), 0);
    bool more = true;
    for (int away = 0; more; ++away) {
        more = false;
        pairs_.clear();
        for (std::size_t p = 0; p < stations_.size(); ++p) {
            const std::vector<Market::Reached>& near = stations_[p].post->near[need];
            for (; next_[p] < near.size() && near[next_[p]].away == away; ++next_[p]) {
                const int buyer = near[next_[p]].place;
                if (left_[p] > EPSILON && wants_[buyer] > EPSILON) pairs_.push_back({static_cast<int>(p), buyer, 0, INFINITE, 0.0});
            }
            more |= next_[p] < near.size();
        }
        if (pairs_.empty()) continue;
        sharing_.share(pairs_, left_, wants_);
        for (const Sharing::Pair& pair : pairs_)
            if (pair.sent > 0)
                count(need, {good, market_.number(market_.spot(stations_[pair.seller].station)), number(buyers[pair.buyer].spot),
                             static_cast<float>(pair.sent)},
                      buyers[pair.buyer].stocks);
    }
    for (std::size_t p = 0; p < stations_.size(); ++p) {
        const double gave = stations_[p].brought[good] - left_[p];
        if (gave <= 0) continue;
        stations_[p].brought[good] = left_[p];
        stations_[p].handed[good] += gave;
        stations_[p].handed_for.add({need, good}, gave);
    }
}

// Brings the player's part of what their own buildings made of a good into the stations around while they
// have room, before any of it is handed out around them; that waiting for the player's trains first.
void MonthOfTrade::gather_owned(Good good) {
    if (!any_owned_[good] || is_wired(good)) return;
    const std::vector<int>& makers = market_.makers[good];
    std::vector<Market::Seller>& sellers = market_.sellers[good];
    for (const bool reserved : {true, false}) {
        left_.assign(sellers.size(), 0.0);
        bool any = false;
        for (const int i : makers) {
            const Make& make = market_.makes[i];
            if (make.mine <= 0 || market_.groups[make.group].reserved != reserved) continue;
            left_[make.seller] += make.mine;
            any = true;
        }
        if (!any) continue;
        const std::vector<double> offered = left_;
        take_in(good);
        for (std::size_t p = 0; p < stations_.size(); ++p) {
            const double taken = stations_[p].room[good] - rooms_[p];
            stations_[p].room[good] = rooms_[p];
            if (taken > 0) keep_owned(stations_[p], good, taken, reserved);
        }
        for (std::size_t s = 0; s < sellers.size(); ++s) sellers[s].sold += offered[s] - left_[s];
        for (const int i : makers) {
            Make& make = market_.makes[i];
            if (make.mine <= 0 || market_.groups[make.group].reserved != reserved) continue;
            make.sent += make.mine * ratio(offered[make.seller] - left_[make.seller], offered[make.seller]);
            make.mine = 0.0;
        }
    }
}

void MonthOfTrade::keep_owned(StationMonth& station, Good good, double amount, bool reserved) {
    const double kept = reserved ? amount : std::min(amount, station.trains_room[good]);
    if (kept > 0) {
        station.trains_room[good] = std::max(0.0, station.trains_room[good] - kept);
        station.owned_reserved[good] += kept;
    }
    if (amount > kept) {
        station.brought[good] += amount - kept;
        station.owned_brought[good] += amount - kept;
    }
}

// Lets the stations take what no building around took of a good into their stockpiles, for trains.
void MonthOfTrade::gather(Good good) {
    std::vector<Market::Seller>& sellers = market_.sellers[good];
    if (sellers.empty() || is_wired(good)) return;
    left_.resize(sellers.size());
    for (std::size_t s = 0; s < sellers.size(); ++s) left_[s] = std::max(sellers[s].offered - sellers[s].sold, 0.0);
    before_ = left_;
    take_in(good);
    for (std::size_t s = 0; s < sellers.size(); ++s) sellers[s].sold += before_[s] - left_[s];
    for (std::size_t p = 0; p < stations_.size(); ++p) {
        const double taken = stations_[p].room[good] - rooms_[p];
        stations_[p].room[good] = rooms_[p];
        if (taken > 0) stations_[p].gathered[good] += taken;
    }
}

// Lets the stations take what the sellers of a good have `left_` while they have room: each cell's goes to
// the nearest station first, stations as near sharing it by the room they have. Leaves that in `rooms_`.
void MonthOfTrade::take_in(Good good) {
    const std::vector<Market::Seller>& sellers = market_.sellers[good];
    rooms_.resize(stations_.size());
    next_.assign(stations_.size(), 0);
    for (std::size_t p = 0; p < stations_.size(); ++p) rooms_[p] = stations_[p].room[good];
    bool more = !stations_.empty();
    for (int away = 0; more; ++away) {
        more = false;
        pairs_.clear();
        for (std::size_t p = 0; p < stations_.size(); ++p) {
            const std::vector<Market::Reached>& far = stations_[p].post->far[good];
            for (; next_[p] < far.size() && far[next_[p]].away == away; ++next_[p]) {
                const int seller = far[next_[p]].place;
                if (left_[seller] > EPSILON && rooms_[p] > EPSILON) pairs_.push_back({seller, static_cast<int>(p), 0, INFINITE, 0.0});
            }
            more |= next_[p] < far.size();
        }
        if (pairs_.empty()) continue;
        sharing_.share(pairs_, left_, rooms_);
        for (const Sharing::Pair& pair : pairs_)
            if (pair.sent > 0)
                went.to_stations.push_back({good, number(sellers[pair.seller].spot),
                                            market_.number(market_.spot(stations_[pair.buyer].station)), static_cast<float>(pair.sent)});
    }
}

void MonthOfTrade::settle() {
    for (std::size_t at = 0; at < market_.groups.size(); ++at) {
        Group& group = market_.groups[at];
        for (int i = group.makes.first; i < group.makes.last; ++i) {
            Make& make = market_.makes[i];
            const Market::Seller& seller = market_.sellers[make.good][make.seller];
            make.given = make.offered * std::min(ratio(seller.sold, seller.offered), 1.0);
        }
        use_up(group, uses_[at]);
        group.traded = true;
        market_.weigh(group);
    }
    work();
    for (Want& want : market_.wants) want.taken = 0.0;
}

// A works uses up only the inputs of what left it.
void MonthOfTrade::use_up(const Group& group, const std::vector<std::pair<Good, Amounts<Need>>>& uses) {
    for (const auto& [good, needs] : uses) {
        const Make& make = *market_.make_of(group, good);
        const double gone = ratio(make.given, make.offered);
        for (const auto& [need, amount] : needs) {
            Want& want = *market_.want_of(group, need);
            want.stock = std::max(want.stock - gone * amount, 0.0);
        }
    }
}

// Lets the work the buildings make, by how satisfied each is, reach the homes by wire, as faith does.
void MonthOfTrade::work() {
    const std::vector<Market::Buyer>& buyers = market_.buyers[Need::WORK];
    if (buyers.empty()) return;
    left_.clear();
    seller_spots_.clear();
    selling_.clear();
    for (const Group& group : market_.groups) {
        const double made = work_made(group.kind) * group.count * std::min(group.satisfaction.value_or(1.0), 1.0);
        if (made <= 0) continue;
        if (seller_spots_.empty() || seller_spots_.back() != group.spot) {
            seller_spots_.push_back(group.spot);
            left_.push_back(0.0);
        }
        left_.back() += made;
    }
    month_ = left_;
    for (int s = 0; s < size_of(left_); ++s)
        if (left_[s] > EPSILON) selling_.push_back(s);
    const std::vector<int>& takers = market_.takers[Need::WORK];
    all_.assign(buyers.size(), 0.0);
    wanting_ = 0;
    for (std::size_t b = 0; b < buyers.size(); ++b) {
        for (int t = buyers[b].takers.first; t < buyers[b].takers.last; ++t) all_[b] += market_.wants[takers[t]].wants();
        wanting_ += all_[b] > EPSILON;
        buyer_on_[buyers[b].spot] = static_cast<int>(b);
    }
    wants_ = all_;
    walk(shares_of(true), Need::WORK, std::nullopt, nullptr);
    for (std::size_t b = 0; b < buyers.size(); ++b) {
        buyer_on_[buyers[b].spot] = -1;
        const double met = ratio(all_[b] - wants_[b], all_[b]);
        for (int t = buyers[b].takers.first; t < buyers[b].takers.last; ++t) {
            Want& want = market_.wants[takers[t]];
            want.wanted = want.month;
            want.got = want.local = met * want.month;
            market_.weigh(market_.groups[want.group]);
        }
    }
}

}  // namespace rail
