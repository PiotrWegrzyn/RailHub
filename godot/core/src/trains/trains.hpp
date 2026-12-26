// The player's trains: their schedules, their way over the track, and what they load
// (railroads.sim.railway). Every moment each train runs as far as its signals let it, the trains that
// asked for their way first going first; at a stop it unloads, loads and sets off again.
#pragma once

#include <set>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>

#include "../game.hpp"
#include "../trade/store.hpp"
#include "calls.hpp"
#include "network.hpp"
#include "rolling.hpp"
#include "schedules.hpp"
#include "signals.hpp"
#include "train.hpp"

namespace rail {

class Boards;
class Company;
class Money;
class Shown;
class Stations;
class Trade;

class Trains final : public Module {
public:
    explicit Trains(Game& game);
    ~Trains() override;

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void roll(double months) override;
    void month(const Turn& turn) override;
    void station_moved(Cell from, Cell to) override;
    void station_gone(Cell station) override;
    void moved(Dict& saved, const Move& move) const override;

    // ---- what the other parts of the rules ask

    // The stations track joins to at least one other; one it doesn't gathers and hands out nothing.
    const std::set<Cell>& connected() { return network_.connected(); }
    bool joined(Cell station) { return connected().count(station) > 0; }
    // How much more of each good the trains waiting to load at a station can take on.
    Tally<Good> room_at(Cell station);
    double crew_wages() const;  // a month
    double prices() const;      // of all the engines, new

    // ---- the trains

    const std::vector<std::unique_ptr<Train>>& all() const { return trains_; }
    Train* named(std::string_view name) const;
    std::string title(const Train& train) const;  // what the player sees it called
    Schedules& schedules() { return schedules_; }
    Calls& calls() { return calls_; }
    Network& network() { return network_; }
    const Rolling& rolling() const { return rolling_; }

    std::vector<const Engine*> on_sale() const;
    // Of those the newest two of each line on each kind of track, which the player is shown first.
    std::vector<const Engine*> newest_engines() const;
    std::vector<const Engine*> upgrades(const Engine& engine) const;

    // Buys a train to run a schedule, or a new one of its own; nothing without the cash.
    Train* buy(const Engine& engine, Schedule* schedule = nullptr);
    void sell(Train& train);
    static double resale(const Engine& engine);
    static double swap_price(const Train& train, const Engine& engine);
    // Swaps its engine for a newer one of its line, adding more of each stop's last car while the
    // new one can pull them.
    bool swap_engine(Train& train, const Engine& engine);

    double pull(const Train& train) const;        // the share of its top speed it makes with its cars
    double load_share(const Train& train) const;  // of the most its engine pulls
    // The stop the cars a train pulls now are taken to.
    std::optional<Cell> destination(const Train& train) const;
    // What each of a train's cars would earn if it were unloaded there now.
    std::vector<double> cargo_worth(const Train& train);
    static double fare_factor(const Engine& engine, Good good);
    // What a train's ride to its next stop earns and costs: the one it is on, or sets off on next.
    struct Ride {
        double cells, cargo, fuel, loaded_cars, empty_cars;
        int loaded, empty;
        double net() const { return cargo - fuel - loaded_cars - empty_cars; }
    };
    std::optional<Ride> ride(const Train& train, const std::vector<double>* worth = nullptr);
    double way_months(const Engine& engine, Cell here, Cell there);
    // The cell of a station a train coming from one stop and going on to another pulls into.
    Cell arrival_platform(Cell before, Cell station, Cell after, const Engine& engine);

    // Where a train is, so far behind its front, and which way it faces; nothing where it is off the
    // map or still inside the stop it left.
    struct Spot {
        Point at;
        Point way;
    };
    std::optional<Spot> spot(const Train& train, double back = 0.0) const;
    Signals& signals(bool guideways) { return guideways ? guideways_ : rails_; }

    Game& game() { return game_; }
    // The stations, their platforms and sheds as the rules know them; the track itself is the network's.
    const Constructions& built() const { return game_.built; }
    Boards& boards() const;
    Money& money() const;
    Company& company() const;
    Stations& stations() const;
    Trade& trade() const;

    int next_in_queue() { return ++queue_; }

private:
    void run(Train& train, double months, Signals& signals);
    Train* ask_way(Train& train, Signals& signals, double reach);
    bool new_round(Train& train, double months);
    bool set_off(Train& train, double months, Signals& signals);
    void reach_stop(Train& train);
    bool wait_for_load(Train& train, const Stop& stop, double months);
    std::optional<int> free_stall(Cell shed);
    bool to_shed(Train& train, Cell shed, int stall);
    bool out_of_shed(Train& train, Cell station);
    void leave_stuck(Train& train);
    void keep_on_track(Train& train, Signals& signals);
    bool still_laid(const Train& train);
    bool set_off_again(Train& train, Signals& signals, const std::vector<Cell>& cells);
    void choose_platform(Train& train, Signals& signals);
    void maybe_reroute(Train& train, Signals& signals);
    void reroute(Train& train, Signals& signals);
    std::optional<std::size_t> held_end(const Train& train);
    bool take_quickest(Train& train, Signals& signals, const std::vector<Cell>& cells, bool lost = false);
    double onward_cost(Cell platform, Cell after, const Engine& engine);
    double onward_held_cost(const Train& train, const Signals& signals, Cell platform, Cell after);
    int blocked_along(const Train& train, const Signals& signals, const std::vector<Point>& points,
                      const std::vector<Cell>& skip);
    std::vector<Cell> cells_of(Cell stop) const;  // of the station a stop is at
    Cell main_of(Cell stop) const { return built().main_station(stop).value_or(stop); }
    bool outside(const Way& way, std::size_t stretch);  // whether a stretch of a way is outside stops
    void number_trains();

    // ---- what the windows ask (asked.cpp) and do (told.cpp)
    void enter_questions(Api& api);
    void enter_actions(Api& api);
    Train& train_in(const Args& args);
    Schedule& schedule_in(const Args& args);
    std::string shown(const std::string& status) const;  // with the trains it names called by their titles
    std::string standing(Train& train);  // why it stands, and how near a car waiting for a good is to full
    std::string leg_warning(const std::vector<Stop>& stops, std::size_t index, double leg, const Engine& engine);
    std::string warning(const Train& train);
    std::vector<std::pair<std::size_t, double>> long_legs(const std::vector<Stop>& stops, const Engine& engine);
    std::string none_on_sale(const Schedule& schedule);
    Dict about(Train& train);  // as both the list and its own page show it
    List cars_of(Train& train);
    Value told_list();
    Value told(Train& train);
    Value told(Schedule& schedule, int asking);
    Value told_schedules();
    // A stop of a schedule through a train standing in for it: its stops, behind the engine that
    // sets how many cars and how much weight a stop can take.
    Dict told_stop(Schedule& schedule, const Train& view, std::size_t number, const Engine& fuel, int asking);
    By<Good, bool> made_near(Cell station);  // what a station has to send on, whether any came yet or not
    std::vector<std::pair<Good, double>> brought_in(const Train& view, std::size_t number) const;
    Value told_route(const std::vector<Stop>& stops, const Engine& engine, const std::vector<Train*>& riders);

    Game& game_;
    std::vector<std::unique_ptr<Train>> trains_;
    Network network_;
    Rolling rolling_;
    Schedules schedules_;
    Calls calls_;
    Signals rails_, guideways_;
    int asks_ = 0;    // how many times a train has had to queue for the way on
    int queue_ = 0;   // the last place given in the queues of trains waiting to load
    int bought_ = 0;
    std::unique_ptr<Shown> shown_;
};

}  // namespace rail
