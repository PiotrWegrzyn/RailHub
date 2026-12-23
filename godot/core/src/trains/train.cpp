#include "train.hpp"

#include <algorithm>
#include <cmath>

#include "../sums.hpp"
#include "../tables.hpp"
#include "signals.hpp"

namespace rail {

Mark mark_of(Point point) {
    return {static_cast<std::int32_t>(whole(point.x * 10000.0)), static_cast<std::int32_t>(whole(point.y * 10000.0))};
}

Way::Way(std::vector<Point> way, std::vector<double> speed) : points(std::move(way)), speeds(std::move(speed)) {
    ends_.reserve(points.size());
    ends_.push_back(0.0);
    for (std::size_t k = 1; k < points.size(); ++k) {
        const double step = distance(points[k - 1], points[k]);
        ends_.push_back(k == 1 ? step : ends_.back() + step);
    }
}

std::size_t Way::stretch(double along) const {
    const auto found = std::lower_bound(ends_.begin(), ends_.end(), along) - ends_.begin();
    return static_cast<std::size_t>(
        std::min(std::max<std::ptrdiff_t>(found - 1, 0), static_cast<std::ptrdiff_t>(ends_.size()) - 2));
}

int Car::built_as(const Engine& engine) const {
    if (built != 0) return built;
    return generation != 0 ? std::min(generation, engine.top_generation) : engine.top_generation;
}

void Car::fill(const Parcels& parcels) {
    for (const auto& [origin, amount] : parcels) {
        add_parcels(origins, origin, amount);
        load += amount;
    }
}

Parcels Car::empty(double amount) {
    Parcels taken = take_parcels(origins, amount, load);
    load -= amount;
    return taken;
}

bool Stop::add_car(const Asked& car, int most) {
    if (static_cast<int>(cars.size()) >= most) return false;
    cars.push_back(car);
    return true;
}

bool Stop::waits() const {
    return std::any_of(cars.begin(), cars.end(), [](const Asked& one) { return one.wait; });
}

bool Stop::waits_for_all() const {
    return std::all_of(cars.begin(), cars.end(), [](const Asked& one) { return one.wait; });
}

void Stop::wait_for_all(bool wait) {
    for (Asked& one : cars) one.wait = wait;
}

bool Stop::same_cars(const Stop& other) const {
    return std::equal(cars.begin(), cars.end(), other.cars.begin(), other.cars.end(),
                      [](const Asked& a, const Asked& b) { return a.cargo == b.cargo && a.generation == b.generation; });
}

std::vector<Stop> Schedule::own_stops() const {
    std::vector<Stop> found;
    for (const Stop& one : stops)
        if (!one.automatic) found.push_back(one);
    return found;
}

Schedule::Shape Schedule::shape_of(const std::vector<Stop>& stops) {
    Shape found;
    for (const Stop& one : stops) found.emplace_back(one.cell, one.refuel_only);
    return found;
}

std::vector<std::vector<Asked>> Schedule::loading_of(const std::vector<Stop>& stops) {
    std::vector<std::vector<Asked>> found;
    for (const Stop& one : stops) found.push_back(one.cars);
    return found;
}

bool in_its_look(const Engine& engine, const Car& car) {
    if (!car.dining && car.good != Good::PASSENGERS && car.good != Good::MAIL) return false;
    if (engine.maglev()) return true;
    const List& pulling = table("windows", "COACHES").list();
    return car.built_as(engine) >= table("windows", "COACHES_FROM").integer() &&
           std::any_of(pulling.begin(), pulling.end(), [&](const Value& one) { return one.text() == engine.name; });
}

double length_behind(const Engine& engine, const Car& car, bool first, bool last) {
    if (in_its_look(engine, car))
        if (const Value* found = table("trains", "OWN_COACH_LENGTHS").find(engine.name)) return (*found)[first ? 0 : last ? 2 : 1].real();
    return car_length(car.good, car.built_as(engine), engine.maglev());
}

Train::Train() = default;
Train::~Train() = default;

void Train::couple(std::vector<Car> cars) {
    cars_ = std::move(cars);
    length_for_ = nullptr;
}

void Train::couple(std::vector<Car> cars, double behind) {
    cars_ = std::move(cars);
    behind_ = behind;
    length_for_ = engine;
}

double Train::tonnes() const {
    return sum_of(cars_, [](const Car& car) { return car.tonnes(); });
}

double Train::length() const { return engine->length + cars_length(); }

double Train::cars_length() const {
    if (length_for_ == engine) return behind_;
    Sum behind;
    const std::size_t first = static_cast<std::size_t>(engine->own_cars);
    for (std::size_t i = first; i < cars_.size(); ++i)
        behind += length_behind(*engine, cars_[i], i == first, i + 1 == cars_.size());
    behind_ = behind;
    length_for_ = engine;
    return behind_;
}

double Train::speed_up(double months, double pickup) {
    const double start = pace;
    if (start >= 1.0 || months <= 0) return start;
    const double rise = months / pickup;
    if (start + rise <= 1.0) {
        pace = start + rise;
        return start + rise / 2;
    }
    const double rising = (1.0 - start) * pickup;
    pace = 1.0;
    return (rising * (start + 1.0) / 2 + months - rising) / months;
}

std::size_t Train::leaving_index() const {
    const int count = static_cast<int>(stops.size());
    return static_cast<std::size_t>(((heading - 1) % count + count) % count);
}

int Train::onward(int index) const {
    const int count = static_cast<int>(stops.size());
    for (int step = 1; step <= count; ++step) {
        const int following = (index + step) % count;
        if (!stops[static_cast<std::size_t>(following)].refuel_only) return following;
    }
    return (index + 1) % count;
}

int Train::before(int index) const {
    const int count = static_cast<int>(stops.size());
    for (int step = 1; step <= count; ++step) {
        const int earlier = (index - step + count) % count;
        if (!stops[static_cast<std::size_t>(earlier)].refuel_only) return earlier;
    }
    return (index - 1 + count) % count;
}

void Train::restart() {
    platform.reset();
    heading = 1;
    called = false;
    arrivals = 0;
    waiting = 0.0;
    queued = 0;
    refuelling = 0.0;
    path.reset();
    pace = 0.0;
    giving_way = nullptr;
    waited = 0.0;
    stood = 0.0;
    gave_way_to.clear();
    first = false;
}

void Train::cars_changed(int index) {
    if (path || stops.empty()) return;
    if (leaving_index() == static_cast<std::size_t>(index) % stops.size()) {
        called = false;
        waiting = 0.0;
    }
}

std::string Train::number() const { return name.substr(name.rfind(' ') + 1); }

bool between_rounds(const Train& train) {
    return train.stops.size() < 2 || train.arrivals == 0 || train.leaving_index() == 0 || train.away > 0;
}

Value as_value(const Stop& stop) {
    return Dict{{"cell", stop.cell},
                {"cars", listed(stop.cars,
                                [](const Asked& one) {
                                    return Dict{{"cargo", as_value(one.cargo)}, {"generation", one.generation}, {"wait", one.wait}};
                                })},
                {"refuel_only", stop.refuel_only},
                {"auto", stop.automatic}};
}

Stop stop_from(const Value& read) {
    Stop stop;
    stop.cell = read["cell"].cell();
    for (const Value& one : read["cars"].list())
        stop.cars.push_back({cargo_from(one["cargo"]), static_cast<int>(one["generation"].integer()), one["wait"].truth()});
    stop.refuel_only = read["refuel_only"].truth();
    stop.automatic = read["auto"].truth();
    return stop;
}

}  // namespace rail
