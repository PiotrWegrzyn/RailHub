// A train with all it keeps from moment to moment, the stops it calls at, the cars it pulls and the
// schedule it runs (railroads.sim.trains, railroads.sim.schedules).
#pragma once

#include <cstdint>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>

#include "../grid.hpp"
#include "../trade/amounts.hpp"
#include "stock.hpp"

namespace rail {

// A point on the map as signalling compares them: in ten thousandths of a cell.
struct Mark {
    std::int32_t x = 0;
    std::int32_t y = 0;
    bool operator==(const Mark&) const = default;
    bool operator<(const Mark& other) const { return x != other.x ? x < other.x : y < other.y; }
    Point point() const { return {x / 10000.0, y / 10000.0}; }
};
Mark mark_of(Point point);

// A train's way across one cell outside stations: how far along its path it enters and leaves the
// cell, and by which points. Track through a corner runs between two cells beside it: a train going
// through it touches both (`touch`) there and then.
struct Pass {
    int cell = 0;  // Grid::flat
    double start = 0.0;
    double end = 0.0;
    Mark entry;
    Mark exit;
    bool touch = false;
    int lane = 0;  // which track of quadruple track it takes
};

// Track a train holds: a crossing of its path, and whether it took it standing there without holding
// up the trains already holding it.
struct Claim {
    Pass pass;
    bool soft = false;
};

// A way along the track: the points on it and the speed on each stretch between them. Trains share
// the ways that were found for them, so nothing in it changes; what it works out once is kept.
struct Way {
    std::vector<Point> points;
    std::vector<double> speeds;

    Way(std::vector<Point> way, std::vector<double> speed);
    // How far along it each of its points lies.
    const std::vector<double>& ends() const { return ends_; }
    double length() const { return ends_.back(); }
    // The stretch, by the point it starts at, that holds the place this far along.
    std::size_t stretch(double along) const;

    // The cells outside stations it crosses, and the state of the track they were worked out for
    // (signals.cpp): a station may be built on it while a train runs along.
    mutable std::shared_ptr<const std::vector<Pass>> crossings;
    mutable int crossings_for = -1;

private:
    std::vector<double> ends_;
};
using WayPtr = std::shared_ptr<const Way>;

struct Car {
    Good good{};  // for a car of several, the one it carries or carried last
    double load = 0.0;
    Parcels origins;
    double capacity = 0.0;
    bool dining = false;  // an express's dining car, which carries nothing
    Cargo mix;            // the goods it takes whichever of; none for a car of one good
    double tare = 0.0;
    int generation = 0;  // asked for; 0 for the newest its engine pulls
    int built = 0;       // built as when last made ready; 0 until then

    bool mixed() const { return !mix.goods.empty(); }
    Cargo cargo() const { return mixed() ? mix : Cargo(good); }
    int built_as(const Engine& engine) const;
    double tonnes() const { return tare + load * unit_tonnes(good); }
    void fill(const Parcels& parcels);
    Parcels empty(double amount);
};

// What a stop asks for one of the cars taken on there.
struct Asked {
    Cargo cargo;
    int generation = 0;  // 0 for the newest its engine pulls
    bool wait = false;   // whether the train waits there until it is full
    bool operator==(const Asked&) const = default;
};

struct Stop {
    Cell cell;
    std::vector<Asked> cars;
    bool refuel_only = false;
    bool automatic = false;  // a refuelling stop the game put in, not the player

    bool add_car(const Asked& car, int most);
    bool waits() const;  // for any of its cars
    bool waits_for_all() const;
    void wait_for_all(bool wait);
    bool same_cars(const Stop& other) const;  // but for which are waited for
};

// Whether a car runs in the look of the engine ahead of it, as those of high-speed trains do.
bool in_its_look(const Engine& engine, const Car& car);
// How long a car is behind an engine, in cells: one in the engine's look as long as its model.
double length_behind(const Engine& engine, const Car& car, bool first, bool last);

struct Schedule {
    std::string name;
    std::vector<Stop> stops;
    std::string label;    // the name the player gave it
    bool manual = false;  // the player sets its refuelling stops
    int version = 0;      // goes up when its stops change
    std::string problem;  // why some of its trains can't make the round
    double tank = 0.0;    // its refuelling stops were planned for

    using Shape = std::vector<std::pair<Cell, bool>>;
    Shape shape;                                      // as last settled
    std::vector<std::vector<Asked>> loading;          // as last settled
    std::optional<std::pair<int, Shape>> planned_for;  // the railway's version and the player's stops
    std::map<int, double> rides;                      // what the last ride from each stop earned
    int rides_version = -1;

    std::vector<Stop> own_stops() const;  // the player's
    static Shape shape_of(const std::vector<Stop>& stops);
    static std::vector<std::vector<Asked>> loading_of(const std::vector<Stop>& stops);
};

enum class Shed { NONE, GOING, INSIDE, LEAVING };

struct Course;

struct Train {
    Train();
    ~Train();
    Train(const Train&) = delete;
    Train& operator=(const Train&) = delete;

    std::string name;  // what the rules know it by, with the number it was bought as last
    std::string label;  // the name the player gave it
    const Engine* engine = nullptr;
    std::vector<Stop> stops;
    int heading = 1;       // the stop it is bound for
    bool called = false;   // whether it called at the stop it is leaving
    int arrivals = 0;      // stops reached since it set off from its first
    double waiting = 0.0;  // how much longer it waits for its cars to fill, in months
    int queued = 0;        // its place among those waiting to load
    std::optional<Cell> loaded_at;

    WayPtr path;  // none while it stands at a stop
    WayPtr came_by;  // to the stop it last reached
    double along = 0.0;
    std::string status = "Waiting for stops";
    double pace = 0.0;  // the share of its full speed it runs at
    const Train* giving_way = nullptr;
    double waited = 0.0;  // at signals since it last set off, in months
    double stood = 0.0;
    std::vector<std::string> gave_way_to;

    std::vector<Claim> claims;
    WayPtr claims_for;
    double cleared = 0.0;  // how far along its path its way is set
    int asked = 0;         // its place in the queue for the way on, 0 for none
    int lane = 1;
    int laid_for = -1;
    bool stranded = false;
    bool first = false;  // the player put it before every other
    std::pair<double, int> platform_check = {-1.0, -1};
    double leg_length = 0.0;
    int reroute_marks = 0;
    int reroute_waits = 0;

    bool sanded = false;
    std::optional<Cell> platform;
    Shed shed = Shed::NONE;
    int stall = 0;

    Schedule* schedule = nullptr;
    const Schedule* taken_from = nullptr;  // whose stops these are, and which version of them
    int taken_version = -1;
    double refuelling = 0.0;
    double away = 0.0;
    double takings = 0.0;
    std::optional<double> last_round;
    double leg = 0.0;

    // The cars it pulls; set anew when others are coupled, so its length is worked out once.
    const std::vector<Car>& cars() const { return cars_; }
    std::vector<Car>& cars() { return cars_; }
    void couple(std::vector<Car> cars);
    void couple(std::vector<Car> cars, double behind);  // as long as they were reckoned then
    double tonnes() const;
    double length() const;
    double cars_length() const;  // of those behind its engine

    // Picks up speed for so many months; returns its average pace meanwhile.
    double speed_up(double months, double pickup);
    const Stop& leaving() const { return stops[leaving_index()]; }
    std::size_t leaving_index() const;
    std::size_t bound_index() const { return static_cast<std::size_t>(heading) % stops.size(); }
    int onward(int index) const;  // the next stop that isn't only for refuelling
    int before(int index) const;  // and the one before
    void restart();
    void cars_changed(int index);
    std::string number() const;  // the last word of its name

    int order = 0;    // its place among the trains
    int place = -1;   // and among those signalled with it
    std::unique_ptr<Course> course;  // what signalling worked out of its way

private:
    std::vector<Car> cars_;
    mutable double behind_ = 0.0;
    mutable const Engine* length_for_ = nullptr;
};

// Whether a train standing at a station is not out on a round.
bool between_rounds(const Train& train);

Value as_value(const Stop& stop);
Stop stop_from(const Value& read);

}  // namespace rail
