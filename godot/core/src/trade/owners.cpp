#include "owners.hpp"

#include <algorithm>

#include "../building/building.hpp"
#include "../money/boards.hpp"
#include "../money/money.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../words.hpp"

namespace rail {

namespace {

constexpr int YEAR = 12;

const Value& rule(const char* constant) { return table("ownership", constant); }
int whole(const char* constant) { return static_cast<int>(rule(constant).integer()); }

double control() {
    static const double SHARE = rule("CONTROL").real();
    return SHARE;
}

bool is_power_plant(BuildingKind kind) {
    static const auto PLANTS = [] {
        By<BuildingKind, bool> found(false);
        for (const BuildingKind one : names_in<BuildingKind>(rule("POWER_PLANTS"))) found[one] = true;
        return found;
    }();
    return PLANTS[kind];
}

// How many times its price at full satisfaction a building costs at this one.
double satisfaction_price(double satisfaction) {
    static const std::vector<std::pair<double, double>> POINTS = [] {
        std::vector<std::pair<double, double>> found;
        for (const Value& one : rule("PRICE_BY_SATISFACTION").list()) found.emplace_back(one[0].real(), one[1].real());
        return found;
    }();
    if (satisfaction <= POINTS.front().first) return POINTS.front().second;
    for (std::size_t i = 1; i < POINTS.size(); ++i) {
        const auto& [from, low] = POINTS[i - 1];
        const auto& [to, high] = POINTS[i];
        if (satisfaction < to) return (high - low) / (to - from) * (satisfaction - from) + low;
    }
    return POINTS.back().second;
}

}  // namespace

void Owners::load(const Value& read) {
    game_.module<Works>().shares().when_lost = [this](Cell cell, BuildingKind kind, int left) { hold_at_most({kind, cell}, left); };
    company_ = rule("COMPANY").text();
    if (!read) return;
    for (const Value& one : read["lots"].list()) {
        std::vector<Lot>& lots = lots_[{named<BuildingKind>(one[0].text()), one[1].cell()}];
        for (const Value& lot : one[2].list())
            lots.push_back({static_cast<int>(lot[0].integer()), static_cast<int>(lot[1].integer())});
    }
    for (const Value& one : read["reserved"].list())
        reserved_.insert({named<BuildingKind>(one[0].text()), one[1].cell()});
    company_ = read["company"].text();
}

Value Owners::value() const {
    return Dict{{"lots", listed(lots_,
                                [](const auto& one) {
                                    return List{name_of(one.first.first), one.first.second,
                                                listed(one.second, [](const Lot& lot) { return List{lot.until, lot.shares}; })};
                                })},
                {"reserved", listed(reserved_, [](const Place& one) { return List{name_of(one.first), one.second}; })},
                {"company", company_}};
}

int Owners::owned(Place place) const { return game_.module<Works>().shares().of(place.second, place.first); }

int Owners::total(Place place) const {
    return Shares::in_one() * game_.module<Works>().shares().count(place.second, place.first);
}

bool Owners::controls(Place place) const {
    const int all = total(place);
    return all > 0 && owned(place) >= control() * all;
}

Problem Owners::reserve(Place place, bool on) {
    if (on && !controls(place))
        return "Control " + percent(control()) + " of a " + name_of(place.first) + " to reserve its goods";
    if (on) reserved_.insert(place);
    else reserved_.erase(place);
    ++version_;
    return std::nullopt;
}

std::vector<Owners::Place> Owners::places() const { return game_.module<Works>().shares().places(); }

std::optional<double> Owners::price(Place place) const {
    static const double PLANT_PRICE = rule("POWER_PLANT_PRICE").real();
    static const int YEARS = whole("PAYBACK_YEARS");
    if (is_power_plant(place.first)) return PLANT_PRICE;
    const Boards& boards = game_.module<Boards>();
    const Amounts<Good> makes =
        is_port(place.first) ? ports_.gives_at(place.second) : kinds_.of(place.first, boards.year()).makes;
    if (makes.empty()) return std::nullopt;
    return YEAR * YEARS * sum_of(makes, [&](const auto& one) { return one.second * boards.market_price(one.first); });
}

std::optional<double> Owners::lot_price(Place place) const {
    std::optional<double> found = price(place);
    if (!found) return found;
    *found = *found * lot() / Shares::in_one();
    if (!is_power_plant(place.first)) *found *= satisfaction_price(ledger_.satisfaction(place));
    return found;
}

double Owners::worth() const {
    double found = 0.0;
    for (const Place& place : places())
        if (const auto price = lot_price(place)) found += static_cast<double>(owned(place)) / lot() * *price;
    return found;
}

int Owners::lot() {
    static const int SHARES = whole("LOT");
    return SHARES;
}

const std::vector<int>& Owners::lots() {
    static const std::vector<int> LOTS = [] {
        std::vector<int> found;
        for (const Value& one : rule("LOTS").list()) found.push_back(static_cast<int>(one.integer()));
        return found;
    }();
    return LOTS;
}

Problem Owners::buy(Place place, int shares) {
    static const int HELD = whole("HOLD_MONTHS");
    const auto price = lot_price(place);
    const std::string kind = name_of(place.first);
    if (!price) return "A " + kind + " cannot be bought";
    if (owned(place) + shares > total(place))
        return "There are not " + std::to_string(shares) + " shares of the " + kind + "s here left to buy";
    if (!game_.module<Money>().pay(*price * shares / lot(), "shares bought")) return "Not enough cash";
    lots_[place].push_back({game_.months() + HELD, shares});
    game_.module<Works>().shares().own(place.second, place.first, shares);
    ++version_;
    return std::nullopt;
}

Problem Owners::sell(Place place, int shares) {
    const auto price = lot_price(place);
    if (owned(place) == 0 || !price) return "You own no shares of a " + name_of(place.first) + " here";
    const int free = sellable(place);
    if (free == 0) return "These shares can be sold from " + std::to_string(*sellable_from(place));
    const int sold = std::min(shares, free);
    game_.module<Money>().earn(*price * sold / lot(), "shares sold");
    game_.module<Works>().shares().sell(place.second, place.first, sold);
    ++version_;
    return std::nullopt;
}

std::vector<Owners::Lot> Owners::held_back(Place place) const {
    std::vector<Lot> found;
    if (const auto lots = lots_.find(place); lots != lots_.end())
        std::ranges::copy_if(lots->second, std::back_inserter(found), [&](const Lot& lot) { return lot.until > game_.months(); });
    return found;
}

void Owners::hold_at_most(Place place, int shares) {
    const auto lots = lots_.find(place);
    if (lots == lots_.end()) return;
    for (Lot& lot : lots->second) {
        lot.shares = std::min(lot.shares, shares);
        shares -= lot.shares;
    }
    std::erase_if(lots->second, [](const Lot& lot) { return lot.shares == 0; });
}

int Owners::sellable(Place place) const {
    int free = owned(place);
    for (const Lot& lot : held_back(place)) free -= lot.shares;
    return std::max(free, 0);
}

std::optional<int> Owners::sellable_from(Place place) const {
    const std::vector<Lot> lots = held_back(place);
    if (lots.empty()) return std::nullopt;
    return game_.clock.year_of(lots.front().until);
}

}  // namespace rail
