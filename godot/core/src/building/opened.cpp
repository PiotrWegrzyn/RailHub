#include "opened.hpp"

#include <algorithm>

namespace rail {

void Opened::load(const Value& start) {
    era = static_cast<int>(start["era"].integer());
    electric = start["electric"].truth();
    maglev = start["maglev"].truth();
    quadruple = start["quadruple"].truth();
    for (const Value& one : start["bridges"].list()) bridges.push_back(named<Bridge>(one.text()));
    prices = start["prices"];
}

Value Opened::start() const {
    return Dict{{"era", era},
                {"electric", electric},
                {"maglev", maglev},
                {"quadruple", quadruple},
                {"bridges", listed(bridges, [](Bridge one) { return name_of(one); })},
                {"prices", prices}};
}

bool Opened::has(Bridge bridge) const { return std::find(bridges.begin(), bridges.end(), bridge) != bridges.end(); }

}  // namespace rail
