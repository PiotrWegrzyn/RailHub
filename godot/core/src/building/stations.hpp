// The player's stations: what each is called, how far it was raised and what stands in it
// (railroads.sim.railway, facilities and places). A station goes by the cell it was built in; its
// platforms are the station's too (Constructions::main_station).
#pragma once

#include <map>
#include <optional>
#include <set>
#include <string>
#include <vector>

#include "../constructions.hpp"
#include "place_names.hpp"

namespace rail {

// How many cells round a station and each of its platforms.
struct Reach {
    int delivery = 0;    // it hands goods out to
    int collection = 0;  // it gathers them from
};

// What a facility uses a month, and the level a station has to have for it.
struct FacilityRules {
    Good good;
    double amount;
    int level;
    bool placed;   // stands in a cell beside the station, not in the station itself
    bool by_shed;  // stands by the station's engine shed, which it needs
};
const FacilityRules& rules_of(Facility facility);
// What putting it up costs where a unit of what it uses fetches this much on the market.
double facility_price(Facility facility, double market_price);

class Stations {
public:
    Stations(const Land& land, const Constructions& built) : built_(built), names_(land) {}

    void load(const Value& start);
    Value start() const;

    const std::string& name(Cell station) { return names_.of(station); }
    int level(Cell station) const;
    int storage(Cell station) const;  // how many times its room for goods was raised
    // As far as at its level, but no further than from REACH_LEVEL on.
    Reach reach(Cell station) const;
    static Reach reach_at(int level);
    static int most_level();

    int platforms_left(Cell station) const;
    // The facilities in a station and beside it, the sand tower by its engine shed too.
    std::set<Facility> facilities(Cell station) const;
    int shed_level(Cell shed) const;  // of the engine shed in this cell
    static int shed_stalls(int level);
    static int most_shed_level();

    double upkeep(Cell station, int era) const;  // a month
    std::optional<double> raise_price(Cell station, int era) const;  // nothing at the top level
    std::optional<double> raise_shed_price(Cell shed) const;
    double storage_price(Cell station, int era) const;

    void raise(Cell station);
    void add_storage(Cell station);
    void put_in(Cell station, Facility facility);
    void take_out(Cell station, Facility facility);
    // A station that moved keeps its name, and one pulled down leaves nothing but that.
    void moved(Cell from, Cell to);
    void gone(Cell station);

    // Goes up with every change to a name, a level, storage or what stands in a station itself.
    int version() const { return version_; }

private:
    const Constructions& built_;
    PlaceNames names_;
    std::map<Cell, int> levels_, storage_;
    std::map<Cell, std::set<Facility>> tucked_;
    int version_ = 0;
};

}  // namespace rail
