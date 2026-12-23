// The rounds groups of trains run (railroads.sim.schedules). Each train keeps its own copy of its
// schedule's stops, with as many of each stop's cars as its engine can pull, and takes up changed
// stops once it is back at its first. Unless the player set them by hand, the game puts in the
// refuelling stops for the weakest train that can make the round.
#pragma once

#include <memory>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "network.hpp"
#include "train.hpp"

namespace rail {

class Trains;

class Schedules {
public:
    explicit Schedules(Trains& trains) : trains_(trains) {}

    const std::vector<std::unique_ptr<Schedule>>& all() const { return all_; }
    Schedule* named(std::string_view name) const;
    Schedule& make();
    Schedule& kept(std::unique_ptr<Schedule> schedule);  // read from a start
    int made() const { return made_; }
    void set_made(int made) { made_ = made; }
    bool remove(Schedule& schedule);  // one no train runs

    // The schedule the player is setting up, whose trains stand at their stops until that is done.
    Schedule* held = nullptr;
    bool holds(const Train& train) const { return held != nullptr && train.schedule == held; }

    std::vector<Train*> trains(const Schedule& schedule) const;
    // The name the player gave it, or the first and last station of their stops.
    std::string title(const Schedule& schedule);
    static int most_cars();  // that a stop holds

    // Moves a train to another schedule, whose stops it takes up after its round.
    void join(Train& train, Schedule& schedule);
    // Lets the player set the refuelling stops by hand, or gives them back to the game.
    void set_manual(Schedule& schedule, bool manual);
    // Brings a schedule in step after any change: plans its refuelling again if needed, then hands
    // changed cars to its trains at once and changed stops to those not out on a round.
    void settle(Schedule& schedule, bool replan = false);
    // The schedule whose stops a train has yet to take up.
    Schedule* due(const Train& train) const;
    void take_up(Train& train, Schedule& schedule);
    void ridden(const Train& train, std::size_t index, double earned);  // from that stop to the next
    // Gives a train whose stops are its schedule's that schedule's cars again, taking new ones at once
    // at the stop it stands at.
    void refit(Train& train, const Schedule& schedule);
    void grow(Schedule& schedule, const Train& train);  // to fill a bigger engine

    // How many of a stop's cars a train takes on there at the most.
    std::size_t taken(const Train& train, const Stop& stop) const;
    bool add_car(const Engine& engine, Stop& stop, const Asked& car) const;

    void drop(const std::set<Cell>& gone);
    void moved(Cell from, Cell to);

    void plan(Schedule& schedule);
    // Why a train behind this engine would stand rather than run the schedule; empty if it would run.
    std::string cannot_run(const Schedule& schedule, const Engine& engine);
    // Of its trains' engines and those on sale that carry freight, the one pulling the most cars.
    const Engine& biggest_engine(const Schedule& schedule) const;
    // How long the way from each stop to the next is, the last to the first, from the platform a
    // train pulls into there coming from the stop before; none where no track joins them.
    std::vector<std::optional<double>> leg_lengths(const std::vector<Stop>& stops, const Engine& engine);
    std::pair<int, Schedule::Shape> planned_key(const Schedule& schedule) const;

private:
    using Tanks = std::vector<std::pair<double, const Engine*>>;

    std::vector<Stop> fitted(const Train& train, const Schedule& schedule) const;
    void fill(const Engine& engine, Stop& stop, const Stop& pattern) const;
    std::vector<const Engine*> engines(const Schedule& schedule) const;
    Tanks tanks(const Schedule& schedule) const;
    std::optional<std::vector<Stop>> plan_for(const std::vector<Stop>& own, double tank, const Engine& engine, std::string& failure);
    std::string manual_problem(const Schedule& schedule, const Tanks& tanks);
    std::string missing_track(const std::vector<Stop>& stops, const std::vector<const Engine*>& engines);
    std::optional<std::vector<Cell>> refuel_chain(Cell start, Cell end, double reach);
    bool same_station(Cell one, Cell other) const;

    Trains& trains_;
    std::vector<std::unique_ptr<Schedule>> all_;
    int made_ = 0;
};

}  // namespace rail
