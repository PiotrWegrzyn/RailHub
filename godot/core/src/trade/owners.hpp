// The shares of buildings the player buys and sells, what they fetch, and what they give
// (railroads.sim.ownership): control of the buildings, and their goods kept for the player's trains.
#pragma once

#include <map>
#include <optional>
#include <set>
#include <utility>
#include <vector>

#include "../building/shares.hpp"
#include "../game.hpp"
#include "kinds.hpp"
#include "ledger.hpp"
#include "ports.hpp"

namespace rail {

class Owners {
public:
    using Place = Ledger::Place;  // the buildings of a kind in a cell

    Owners(Game& game, const Kinds& kinds, const Ports& ports, const Ledger& ledger)
        : game_(game), kinds_(kinds), ports_(ports), ledger_(ledger) {}
    void load(const Value& read);
    Value value() const;

    int total(Place place) const;  // shares there are, the player's or not
    int owned(Place place) const;
    bool controls(Place place) const;
    // Whether the player keeps their part of what these buildings make for their trains.
    bool reserves(Place place) const { return reserved_.contains(place) && controls(place); }
    Problem reserve(Place place, bool on);
    std::vector<Place> places() const;  // where the player owns any

    // What a whole building costs at full satisfaction, and what a lot of shares does or fetches
    // now; nothing for what can't be bought.
    std::optional<double> price(Place place) const;
    std::optional<double> lot_price(Place place) const;
    double worth() const;  // of all the player's shares, sold now
    static int lot();      // the fewest shares bought or sold at once
    static const std::vector<int>& lots();

    Problem buy(Place place, int shares);
    Problem sell(Place place, int shares);
    int sellable(Place place) const;  // now: all but those bought too short a while ago
    std::optional<int> sellable_from(Place place) const;  // the year the next of those can be

    const std::string& company() const { return company_; }

    // Goes up with every change to who owns what.
    int version() const { return version_; }

private:
    struct Lot {
        int until;  // the month it can be sold from
        int shares;
    };
    std::vector<Lot> held_back(Place place) const;  // those not sellable yet
    // Lets the lots bought be no more than the player still owns there, the newest let go first.
    void hold_at_most(Place place, int shares);

    Game& game_;
    const Kinds& kinds_;
    const Ports& ports_;
    const Ledger& ledger_;
    std::map<Place, std::vector<Lot>> lots_;  // bought one after another
    std::set<Place> reserved_;
    std::string company_;
    int version_ = 0;
};

}  // namespace rail
