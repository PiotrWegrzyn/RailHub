// The player's shares of buildings, as far as building needs them (railroads.sim.ownership).
#pragma once

#include <functional>
#include <map>
#include <utility>

#include "../constructions.hpp"

namespace rail {

class Shares {
public:
    explicit Shares(const Constructions& built) : built_(built) {}
    void load(const Value& start);
    Value start() const;

    static int in_one();  // how many a whole building is
    int count(Cell cell, BuildingKind kind) const;  // of buildings of the kind there
    int of(Cell cell, BuildingKind kind) const;
    // So many buildings of a kind leave a cell, the player's last; how many shares went with them.
    // Called before they do.
    int lose(Cell cell, BuildingKind kind, int gone);
    std::function<void(Cell, BuildingKind, int)> when_lost;  // is told how many the player has left there then
    void own(Cell cell, BuildingKind kind, int shares);
    void sell(Cell cell, BuildingKind kind, int shares);
    std::vector<std::pair<BuildingKind, Cell>> places() const;  // where the player owns any

private:
    const Constructions& built_;
    std::map<std::pair<BuildingKind, Cell>, int> held_;
};

}  // namespace rail
