// What the boards let the player build now, and what goods fetch on the market.
#pragma once

#include <string>
#include <vector>

#include "../game.hpp"

namespace rail {

struct Opened {
    int era = 1;
    bool electric = false;   // an electric engine is on sale
    bool maglev = false;     // a maglev is
    bool quadruple = false;  // the first lines of four tracks have come
    std::vector<Bridge> bridges;
    Value prices;

    void load(const Value& start);
    Value start() const;
    bool has(Bridge bridge) const;
    double market_price(Good good) const { return prices[name_of(good)].real(); }
};

}  // namespace rail
