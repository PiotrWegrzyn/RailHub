#include "schedules.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <map>
#include <queue>
#include <tuple>

#include "../building/building.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "trains.hpp"

namespace rail {

namespace {

std::string cells(double count) {
    char text[32];
    std::snprintf(text, sizeof text, "%.0f", count);
    return text;
}

}  // namespace

Schedule* Schedules::named(std::string_view name) const {
    for (const auto& one : all_)
        if (one->name == name) return one.get();
    return nullptr;
}

Schedule& Schedules::make() {
    auto schedule = std::make_unique<Schedule>();
    schedule->name = "Schedule " + std::to_string(++made_);
    return kept(std::move(schedule));
}

Schedule& Schedules::kept(std::unique_ptr<Schedule> schedule) {
    all_.push_back(std::move(schedule));
    return *all_.back();
}

bool Schedules::remove(Schedule& schedule) {
    if (!trains(schedule).empty()) return false;
    for (const auto& train : trains_.all())
        if (train->taken_from == &schedule) train->taken_from = nullptr;
    if (held == &schedule) held = nullptr;
    std::erase_if(all_, [&](const auto& one) { return one.get() == &schedule; });
    return true;
}

std::vector<Train*> Schedules::trains(const Schedule& schedule) const {
    std::vector<Train*> found;
    for (const auto& train : trains_.all())
        if (train->schedule == &schedule) found.push_back(train.get());
    return found;
}

std::vector<const Engine*> Schedules::engines(const Schedule& schedule) const {
    std::vector<const Engine*> found;
    for (const Train* train : trains(schedule))
        if (std::find(found.begin(), found.end(), train->engine) == found.end()) found.push_back(train->engine);
    return found;
}

std::string Schedules::title(const Schedule& schedule) {
    if (!schedule.label.empty()) return schedule.label;
    const std::vector<Stop> own = schedule.own_stops();
    if (own.empty()) return schedule.name;
    Stations& stations = trains_.stations();
    const std::string first = stations.name(own.front().cell);
    for (auto stop = own.rbegin(); stop != own.rend(); ++stop)
        if (stop->cell != own.front().cell) return first + table("schedules", "DASH").text() + stations.name(stop->cell);
    return first;
}

int Schedules::most_cars() { return static_cast<int>(table("schedules", "MOST_CARS").integer()); }

void Schedules::join(Train& train, Schedule& schedule) {
    Schedule* old = train.schedule;
    train.schedule = &schedule;
    if (old != nullptr && old != &schedule) settle(*old, true);
    settle(schedule, true);
}

void Schedules::set_manual(Schedule& schedule, bool manual) {
    schedule.manual = manual;
    if (manual)
        for (Stop& stop : schedule.stops) stop.automatic = false;
    else
        std::erase_if(schedule.stops, [](const Stop& stop) { return stop.refuel_only; });
    settle(schedule, true);
}

void Schedules::settle(Schedule& schedule, bool replan) {
    if (replan || schedule.planned_for != planned_key(schedule)) plan(schedule);
    const Schedule::Shape shape = Schedule::shape_of(schedule.stops);
    const bool changed = shape != schedule.shape;
    if (changed) {
        schedule.shape = shape;
        ++schedule.version;
    }
    const auto loading = Schedule::loading_of(schedule.stops);
    const bool loaded = loading != schedule.loading;
    schedule.loading = loading;
    if (!changed && !loaded) return;
    for (Train* train : trains(schedule)) {
        if (train->taken_from != &schedule || train->taken_version != schedule.version) {
            if (!train->path && between_rounds(*train)) take_up(*train, schedule);
        } else if (loaded) {
            refit(*train, schedule);
        }
    }
}

Schedule* Schedules::due(const Train& train) const {
    Schedule* schedule = train.schedule;
    if (schedule == nullptr || (train.taken_from == schedule && train.taken_version == schedule->version)) return nullptr;
    return schedule;
}

// If its new stops start at another station, a train unloads where it stands and is off the map for
// as long as the way there takes at its top speed.
void Schedules::take_up(Train& train, Schedule& schedule) {
    std::vector<Stop> stops = fitted(train, schedule);
    const std::optional<Cell> here = train.stops.empty() ? std::nullopt : std::optional(train.leaving().cell);
    if (train.taken_from != &schedule) train.last_round.reset();
    train.takings = 0.0;
    train.taken_from = &schedule;
    train.taken_version = schedule.version;
    if (here && !stops.empty() && !same_station(*here, stops.front().cell)) {
        if (train.away <= 0) {
            Stop leaving;
            leaving.cell = *here;
            trains_.calls().arrive(train, leaving);
        }
        train.away += trains_.way_months(*train.engine, *here, stops.front().cell);
    }
    train.stops = std::move(stops);
    train.restart();
}

void Schedules::ridden(const Train& train, std::size_t index, double earned) {
    Schedule* schedule = train.schedule;
    if (schedule == nullptr || train.taken_from != schedule || train.taken_version != schedule->version) return;
    if (schedule->rides_version != schedule->version) {
        schedule->rides.clear();
        schedule->rides_version = schedule->version;
    }
    schedule->rides[static_cast<int>(index)] = earned;
}

std::vector<Stop> Schedules::fitted(const Train& train, const Schedule& schedule) const {
    std::vector<Stop> stops;
    for (const Stop& pattern : schedule.stops) {
        Stop stop;
        stop.cell = pattern.cell;
        stop.refuel_only = pattern.refuel_only;
        stop.automatic = pattern.automatic;
        if (!pattern.refuel_only) fill(*train.engine, stop, pattern);
        stops.push_back(std::move(stop));
    }
    return stops;
}

std::size_t Schedules::taken(const Train& train, const Stop& pattern) const {
    Stop stop;
    if (!pattern.refuel_only) fill(*train.engine, stop, pattern);
    return stop.cars.size();
}

// With a stop's cars from the left while the engine has room for them and can pull them, leaving out
// those it can't carry.
void Schedules::fill(const Engine& engine, Stop& stop, const Stop& pattern) const {
    for (const Asked& one : pattern.cars) {
        if (!trains_.rolling().can_carry(engine, one.cargo)) continue;
        if (!trains_.rolling().add_car(engine, stop, one)) break;
    }
}

bool Schedules::add_car(const Engine& engine, Stop& stop, const Asked& car) const {
    if (!car.cargo.mixed() && trains_.rolling().capacity(car.cargo.good(), engine, false, car.generation) == 0.0) return false;
    return stop.add_car(car, most_cars());
}

void Schedules::refit(Train& train, const Schedule& schedule) {
    const std::size_t count = std::min(train.stops.size(), schedule.stops.size());
    for (std::size_t k = 0; k < count; ++k) {
        Stop fresh;
        if (!schedule.stops[k].refuel_only) fill(*train.engine, fresh, schedule.stops[k]);
        Stop& own = train.stops[k];
        const bool same = own.same_cars(fresh);
        own.cars = std::move(fresh.cars);
        if (!same) train.cars_changed(static_cast<int>(k));
    }
}

void Schedules::grow(Schedule& schedule, const Train& train) {
    for (Stop& stop : schedule.stops) {
        if (stop.cars.empty() || stop.refuel_only) continue;
        const Asked last = stop.cars.back();
        while (trains_.rolling().add_car(*train.engine, stop, last)) {
        }
    }
}

void Schedules::drop(const std::set<Cell>& gone) {
    for (const auto& schedule : all_)
        if (std::erase_if(schedule->stops, [&](const Stop& stop) { return gone.count(stop.cell) > 0; }) > 0) settle(*schedule);
}

void Schedules::moved(Cell from, Cell to) {
    for (const auto& schedule : all_)
        for (Stop& stop : schedule->stops)
            if (stop.cell == from) stop.cell = to;
}

std::pair<int, Schedule::Shape> Schedules::planned_key(const Schedule& schedule) const {
    return {trains_.built().railway_version(), Schedule::shape_of(schedule.own_stops())};
}

bool Schedules::same_station(Cell one, Cell other) const {
    const Constructions& built = trains_.built();
    return built.main_station(one).value_or(one) == built.main_station(other).value_or(other);
}

// ---- refuelling

void Schedules::plan(Schedule& schedule) {
    schedule.planned_for = planned_key(schedule);
    const Tanks known = tanks(schedule);
    if (schedule.manual) {
        schedule.tank = 0.0;
        schedule.problem = manual_problem(schedule, known);
        return;
    }
    const std::vector<Stop> own = schedule.own_stops();
    schedule.stops = own;
    schedule.tank = 0.0;
    schedule.problem.clear();
    if (own.size() < 2 || known.empty()) {
        schedule.problem = missing_track(own, engines(schedule));
        return;
    }
    std::string first_failure;
    for (const auto& [tank, engine] : known) {
        std::string failure;
        if (auto planned = plan_for(own, tank, *engine, failure)) {
            schedule.stops = std::move(*planned);
            schedule.tank = tank;
            if (!first_failure.empty() && !trains(schedule).empty())
                schedule.problem = "Trains carrying fuel for less than " + cells(tank) + " cells wait: " + first_failure;
            return;
        }
        if (first_failure.empty()) first_failure = failure;
    }
    schedule.problem = first_failure;
}

// The player's stops with refuelling stops between them for an engine with this tank, or why there
// are none. When the platform a train pulls into makes a leg longer than the plan reckoned with, it
// is made again with legs that much shorter.
std::optional<std::vector<Stop>> Schedules::plan_for(const std::vector<Stop>& own, double tank, const Engine& engine, std::string& failure) {
    static const int TRIES = static_cast<int>(table("schedules", "TRIES").integer());
    Stations& stations = trains_.stations();
    double reach = tank;
    for (int k = 0; k < TRIES; ++k) {
        std::vector<Stop> planned;
        for (std::size_t index = 0; index < own.size(); ++index) {
            const Cell here = own[index].cell, there = own[(index + 1) % own.size()].cell;
            planned.push_back(own[index]);
            if (same_station(here, there)) continue;
            if (!trains_.network().route_length(here, there)) {
                failure = "No track from " + stations.name(here) + " to " + stations.name(there);
                return std::nullopt;
            }
            const auto chain = refuel_chain(here, there, reach);
            if (!chain) {
                failure = "From " + stations.name(here) + " to " + stations.name(there) + " no station is within the " +
                          cells(tank) + " cells the " + engine.title + " carries fuel for";
                return std::nullopt;
            }
            for (const Cell cell : *chain) {
                Stop stop;
                stop.cell = cell;
                stop.refuel_only = stop.automatic = true;
                planned.push_back(std::move(stop));
            }
        }
        double longest = 0.0;
        for (const auto& leg : leg_lengths(planned, engine)) longest = std::max(longest, leg.value_or(0.0));
        if (whole(longest) <= tank) return planned;
        reach -= std::max(1.0, std::ceil(longest - tank));
    }
    failure = "The platforms trains pull into make the legs too long to plan";
    return std::nullopt;
}

std::string Schedules::cannot_run(const Schedule& schedule, const Engine& engine) {
    const double tank = engine.tank;
    if (schedule.stops.size() < 2) return "";
    if (schedule.manual) return manual_problem(schedule, tank != 0.0 ? Tanks{{tank, &engine}} : Tanks{});
    if (tank == 0.0 || (schedule.tank != 0.0 && tank >= schedule.tank)) return missing_track(schedule.stops, {&engine});
    std::string failure;
    plan_for(schedule.own_stops(), tank, engine, failure);
    return failure;
}

const Engine& Schedules::biggest_engine(const Schedule& schedule) const {
    std::vector<const Engine*> known = engines(schedule);
    for (const Engine* one : trains_.on_sale())
        if (!one->travellers_only()) known.push_back(one);
    if (known.empty()) return first_engine();
    return **std::max_element(known.begin(), known.end(), [](const Engine* a, const Engine* b) {
        return std::tie(a->cars, a->pull, a->name) < std::tie(b->cars, b->pull, b->name);
    });
}

// Each tank of its trains that burn fuel, smallest first, with an engine that has it; while it has
// none, that of its biggest engine, then the others on sale smallest first.
Schedules::Tanks Schedules::tanks(const Schedule& schedule) const {
    const auto smaller = [](const Engine* a, const Engine* b) { return a->tank < b->tank; };
    std::vector<const Engine*> known;
    for (const Train* train : trains(schedule)) known.push_back(train->engine);
    if (known.empty()) {
        const Engine& biggest = biggest_engine(schedule);
        if (biggest.tank == 0.0) return {};
        known = trains_.newest_engines();
        std::stable_sort(known.begin(), known.end(), smaller);
        known.insert(known.begin(), &biggest);
    } else {
        std::stable_sort(known.begin(), known.end(), smaller);
    }
    Tanks found;
    for (const Engine* one : known)
        if (one->tank != 0.0 && std::none_of(found.begin(), found.end(), [&](const auto& each) { return each.first == one->tank; }))
            found.emplace_back(one->tank, one);
    return found;
}

std::string Schedules::manual_problem(const Schedule& schedule, const Tanks& known) {
    if (known.empty() || schedule.stops.size() < 2) return missing_track(schedule.stops, engines(schedule));
    const auto& [tank, engine] = known.front();
    const auto legs = leg_lengths(schedule.stops, *engine);
    for (std::size_t k = 0; k < legs.size(); ++k) {
        const std::string here = trains_.stations().name(schedule.stops[k].cell);
        const std::string there = trains_.stations().name(schedule.stops[(k + 1) % legs.size()].cell);
        if (!legs[k]) return "No track from " + here + " to " + there;
        if (whole(*legs[k]) > tank)
            return "From " + here + " to " + there + " is " + cells(*legs[k]) + " cells; the " + engine->title +
                   " carries fuel for " + cells(tank);
    }
    return "";
}

// The first leg between its stops that no track joins: none these engines run on, or with none given,
// neither rails nor a guideway.
std::string Schedules::missing_track(const std::vector<Stop>& stops, const std::vector<const Engine*>& engines) {
    std::set<std::pair<bool, bool>> powers;
    for (const Engine* one : engines) powers.emplace(one->electric(), one->maglev());
    if (stops.size() < 2) return "";
    const auto joined = [&](Cell here, Cell there, std::pair<bool, bool> power) {
        return trains_.network().route_length(here, there, {power.first, power.second}).has_value();
    };
    for (std::size_t k = 0; k < stops.size(); ++k) {
        const Cell here = stops[k].cell, there = stops[(k + 1) % stops.size()].cell;
        if (same_station(here, there)) continue;
        std::string kind;
        bool missing = false;
        if (powers.empty()) missing = !joined(here, there, {false, false}) && !joined(here, there, {false, true});
        for (const auto& power : powers) {
            if (joined(here, there, power)) continue;
            missing = true;
            kind = table("schedules", "TRACK_KINDS")[power.first ? "true|false" : power.second ? "false|true" : "false|false"].text();
            break;
        }
        if (missing) return "No " + kind + "track from " + trains_.stations().name(here) + " to " + trains_.stations().name(there);
    }
    return "";
}

// The stations to refuel at on the way, so that no leg is longer than `reach`: the fewest, then those
// with the shortest way; none if the way is short enough, nothing if no stations will do.
std::optional<std::vector<Cell>> Schedules::refuel_chain(Cell start, Cell end, double reach) {
    Network& network = trains_.network();
    const auto direct = network.route_length(start, end);
    if (!direct) return std::nullopt;
    if (whole(*direct) <= reach) return std::vector<Cell>{};
    std::vector<Cell> stations;
    for (const Cell cell : trains_.built().stations())
        if (cell != start) stations.push_back(cell);
    if (std::find(stations.begin(), stations.end(), end) == stations.end()) stations.push_back(end);
    using Cost = std::pair<int, double>;
    std::map<Cell, Cost> best = {{start, {0, 0.0}}};
    std::map<Cell, Cell> before;
    using Open = std::tuple<int, double, Cell>;
    std::priority_queue<Open, std::vector<Open>, std::greater<>> open;
    open.emplace(0, 0.0, start);
    while (!open.empty()) {
        const auto [hops, length, here] = open.top();
        open.pop();
        if (here == end) {
            std::vector<Cell> chain;
            for (auto from = before.find(end); from != before.end(); from = before.find(from->second)) chain.push_back(from->second);
            std::reverse(chain.begin(), chain.end());
            chain.erase(chain.begin());
            return chain;
        }
        if (Cost(hops, length) > best.at(here)) continue;
        const Point centre = network.grid().centre(here);
        for (const Cell other : stations) {
            if (other == here || distance(centre, network.grid().centre(other)) > reach + 1) continue;
            const auto leg = network.route_length(here, other);
            if (!leg || whole(*leg) > reach) continue;
            const Cost cost = {hops + 1, length + *leg};
            const auto known = best.find(other);
            if (known != best.end() && !(cost < known->second)) continue;
            best[other] = cost;
            before[other] = here;
            open.emplace(cost.first, cost.second, other);
        }
    }
    return std::nullopt;
}

std::vector<std::optional<double>> Schedules::leg_lengths(const std::vector<Stop>& stops, const Engine& engine) {
    std::vector<std::optional<double>> found;
    if (stops.size() < 2) return found;
    for (std::size_t k = 0; k < stops.size(); ++k) {
        const Cell before = stops[(k + stops.size() - 1) % stops.size()].cell, here = stops[k].cell;
        const Cell there = stops[(k + 1) % stops.size()].cell;
        if (here == there)
            found.emplace_back(0.0);
        else
            found.push_back(trains_.network().route_length(trains_.arrival_platform(before, here, there, engine), there, runs_on(engine)));
    }
    return found;
}

}  // namespace rail
