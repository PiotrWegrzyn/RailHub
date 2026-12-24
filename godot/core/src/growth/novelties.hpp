// The one-off buildings a game may get (railroads.sim.novelties): a few picked as it starts, each rolled for once a
// year in its time and put up by its own rules, the Olympic stadiums and the railway works.
#pragma once

#include <optional>
#include <set>
#include <string>
#include <vector>

#include "../constructions.hpp"
#include "luck.hpp"

namespace rail {

class Growth;

class Novelties {
public:
    // Picks them for a place with so many cells of land, lots for sale included.
    static Novelties pick(int land_cells, Luck& luck);

    void load(const Value& read);  // nothing for a game that gets none
    Value value() const;
    bool any() const { return any_; }

    // Rolls for every one whose time has come, as a year begins, and puts up what is hit.
    void year(Growth& growth);
    // On land just bought: each not built yet, at a share of the chance it had over the years played since `first`.
    void on_new_land(Growth& growth, int year, int first, Luck& luck);

    // Each this game may get: its chance in a year it may come up, when that is, and why none can come up now if so.
    struct Told {
        BuildingKind kind{};
        double chance = 0.0;
        std::string when;
        std::optional<std::string> why_none;
    };
    std::vector<Told> odds(const Growth& growth) const;

private:
    std::optional<Cell> place(const Growth& growth, BuildingKind kind, Luck& luck) const;
    bool host(Growth& growth);
    bool railway_works(Growth& growth);

    bool any_ = false;
    std::vector<BuildingKind> picked_;
    std::set<BuildingKind> built_;
    double olympic_chance_ = 0.0;
    std::vector<Cell> hosts_, works_;
    int railway_works_ = 0;
};

// A town and the cell of a building put up by it.
struct ByTown {
    Cell town, cell;
};
// Builds a kind as near as it can to the biggest town further than HOSTS_APART from each of some cells; with
// `by_stations` a town by the player's stations counts STATION_PULL times its people.
std::optional<ByTown> by_biggest_town(Growth& growth, BuildingKind kind, const std::vector<Cell>& away_from, bool by_stations = false);

}  // namespace rail
