// What buildings make and take, how goods pass between them and the stations, and what the railway
// earns on it (railroads.sim.economy, station_trade, railway).
#pragma once

#include <map>
#include <utility>
#include <vector>

#include "../game.hpp"
#include "demand.hpp"
#include "kinds.hpp"
#include "ledger.hpp"
#include "owners.hpp"
#include "ports.hpp"
#include "store.hpp"
#include "towns.hpp"

namespace rail {

using Load = std::pair<Good, double>;

class Trade final : public Module {
public:
    explicit Trade(Game& game);

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void month(const Turn& turn) override;
    void station_moved(Cell from, Cell to) override;
    void station_gone(Cell station) override;

    const Kinds& kinds() const { return kinds_; }
    Ports& ports() { return ports_; }
    const Ports& ports() const { return ports_; }
    Owners& owners() { return owners_; }
    const Owners& owners() const { return owners_; }
    const Ledger& ledger() const { return ledger_; }

    // What a station holds, its room as it is now, and what the buildings around want of it.
    StationStore& store(Cell station);
    StationDemand& demand(Cell station);

    // The town a station belongs to, worked out once a year, 0 for none; passengers and mail don't
    // travel between two stations of the same one.
    int town_of(Cell station);
    bool same_town(Cell station, Cell other) { return town_of(station) != 0 && town_of(station) == town_of(other); }

    // How many times its base price a good carried by train earns: on the boards, by what history
    // makes of it and more for cattle; and how many times more at a station with its facilities.
    double price_factor(Good good) const;
    double facility_pay(Cell station, Good good);

    // What each load would earn if a train unloaded it at a station now, one after another.
    std::vector<double> worth_at(Cell station, const std::vector<Load>& cargo);
    // Lets the buildings around a station take a good that has just reached it, so much of it from a
    // train. Nothing is taken until the month's trade is in the core.
    void hand_out_now(Cell station, Good good, double unloaded = 0.0);
    // Pays the freight for what the buildings around took, and uses up their demand for it.
    void pay_for(Cell station, Need need, Good good, double amount);
    void earn_freight(Cell station, Good good, double amount);
    void sell_own(Good good, double amount);  // of the player's buildings, at the market price

    // Every facility takes a month of what it uses from its station and is paid for.
    void supply_facilities();
    double facility_cost(Cell station, Facility facility);

    // What a station has and gets of each good, and what is wanted of it, as the windows' cards show it.
    List supply(Cell station);
    List wanted(Cell station);

private:
    // Pilgrims crowd the town of St Peter's for so many months more, and pay more to get there.
    struct Pilgrims {
        int town = 0, months = 0;
        double pay = 1.0;
    };
    void lead_pilgrims(const Turn& turn);

    int year() const;
    void enter_shares(Api& api);
    void enter_stations(Api& api);
    // A station at a glance, as its window and the list of stations show it.
    Goods most_made(Cell station) const;  // around it in a month
    List traffic(Cell station);
    Dict about(Cell station);

    Game& game_;
    Kinds kinds_;
    Ports ports_;
    Ledger ledger_;
    Owners owners_;
    Towns towns_;
    Pilgrims pilgrims_;
    std::map<Cell, std::pair<int, int>> towns_of_;  // of each station, and the year it was worked out in
    std::map<Cell, StationStore> stores_;
    std::map<Cell, StationDemand> demands_;
};

}  // namespace rail
