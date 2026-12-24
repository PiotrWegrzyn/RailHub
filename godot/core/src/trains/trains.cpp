#include "trains.hpp"

#include <algorithm>
#include <cmath>

#include "../building/building.hpp"
#include "../money/boards.hpp"
#include "../money/company.hpp"
#include "../money/money.hpp"
#include "../money/prices.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"
#include "shown.hpp"

namespace rail {

Trains::Trains(Game& game)
    : game_(game), network_(game.land, game.built), rolling_(game.module<Boards>()), schedules_(*this), calls_(*this),
      rails_(network_, false), guideways_(network_, true), shown_(std::make_unique<Shown>(*this)) {}

Trains::~Trains() = default;

Boards& Trains::boards() const { return game_.module<Boards>(); }
Money& Trains::money() const { return game_.module<Money>(); }
Company& Trains::company() const { return game_.module<Company>(); }
Stations& Trains::stations() const { return game_.module<Works>().stations(); }
Trade& Trains::trade() const { return game_.module<Trade>(); }

void Trains::month(const Turn&) {}

void Trains::station_moved(Cell from, Cell to) {
    for (const auto& train : trains_) {
        bool calling = false;
        for (Stop& stop : train->stops)
            if (stop.cell == from) {
                stop.cell = to;
                calling = true;
            }
        if (train->loaded_at == from) train->loaded_at = to;
        if (calling) train->restart();
    }
    schedules_.moved(from, to);
}

void Trains::station_gone(Cell station) {
    for (const auto& train : trains_)
        if (std::erase_if(train->stops, [&](const Stop& stop) { return stop.cell == station; }) > 0) train->restart();
    schedules_.drop({station});
}

Tally<Good> Trains::room_at(Cell station) {
    Tally<Good> found;
    for (const auto& train : trains_) {
        if (train->stops.empty() || !(train->shed == Shed::INSIDE || (!train->path && train->waiting > 0))) continue;
        const Stop& stop = train->leaving();
        if (stop.cell != station) continue;
        for (const auto& [good, amount] : calls_.room_for(*train, stop)) found.add(good, amount);
    }
    return found;
}

double Trains::crew_wages() const {
    int crew = 0;
    for (const auto& train : trains_) crew += train->engine->crew;
    return crew * crew_wage(boards().era());
}

double Trains::prices() const {
    double found = 0.0;
    for (const auto& train : trains_) found += train->engine->price;
    return found;
}

Train* Trains::named(std::string_view name) const {
    for (const auto& one : trains_)
        if (one->name == name) return one.get();
    return nullptr;
}

std::string Trains::title(const Train& train) const {
    return train.label.empty() ? train.engine->title + " " + train.number() : train.label;
}

void Trains::number_trains() {
    for (std::size_t k = 0; k < trains_.size(); ++k) trains_[k]->order = static_cast<int>(k);
}

// ---- engines

std::vector<const Engine*> Trains::on_sale() const {
    std::vector<const Engine*> found;
    for (const std::string& name : boards().engines()) found.push_back(&engine_named(name));
    return found;
}

std::vector<const Engine*> Trains::newest_engines() const {
    static const auto SHOWN = table("railway", "NEWEST_SHOWN").integer();
    const std::vector<const Engine*> open = on_sale();
    std::vector<const Engine*> found;
    for (const Engine* one : open)
        if (std::count_if(open.begin(), open.end(), [&](const Engine* newer) { return newer->outdates(*one); }) < SHOWN) found.push_back(one);
    return found;
}

std::vector<const Engine*> Trains::upgrades(const Engine& engine) const {
    std::vector<const Engine*> found = newest_engines();
    std::erase_if(found, [&](const Engine* one) { return one->line() != engine.line() || one->opens_at <= engine.opens_at; });
    return found;
}

Train* Trains::buy(const Engine& engine, Schedule* schedule) {
    const std::vector<const Engine*> open = on_sale();
    if (std::find(open.begin(), open.end(), &engine) == open.end() || !money().pay(engine.price, "trains")) return nullptr;
    auto bought = std::make_unique<Train>();
    Train& train = *bought;
    train.name = table("railway", "TRAIN_NAMES")[name_of(engine.power)].text() + " " + std::to_string(++bought_);
    train.engine = &engine;
    trains_.push_back(std::move(bought));
    number_trains();
    train.schedule = schedule != nullptr ? schedule : &schedules_.make();
    schedules_.settle(*train.schedule, true);
    if (schedules_.due(train) != nullptr) schedules_.take_up(train, *train.schedule);
    return &train;
}

double Trains::resale(const Engine& engine) { return engine.price * table("finance", "TRAIN_RESALE").real(); }

double Trains::swap_price(const Train& train, const Engine& engine) { return engine.price - resale(*train.engine); }

void Trains::sell(Train& train) {
    money().earn(resale(*train.engine), "trains");
    Schedule* schedule = train.schedule;
    for (const auto& other : trains_)
        if (other->giving_way == &train) other->giving_way = nullptr;
    shown_->forget(train);
    std::erase_if(trains_, [&](const auto& one) { return one.get() == &train; });
    number_trains();
    if (schedule != nullptr) schedules_.settle(*schedule, true);
}

bool Trains::swap_engine(Train& train, const Engine& engine) {
    const std::vector<const Engine*> open = upgrades(*train.engine);
    if (std::find(open.begin(), open.end(), &engine) == open.end() || !money().pay(swap_price(train, engine), "trains")) return false;
    train.engine = &engine;
    Schedule* schedule = train.schedule;
    if (schedule == nullptr || schedule->stops.empty()) {
        const auto most = static_cast<std::size_t>(engine.cars);
        for (Stop& stop : train.stops) {
            if (stop.cars.size() > most) stop.cars.resize(most);
            if (stop.cars.empty() || stop.refuel_only) continue;
            const Asked last = stop.cars.back();
            while (rolling_.add_car(engine, stop, last)) {
            }
        }
        return true;
    }
    schedules_.grow(*schedule, train);
    schedules_.settle(*schedule, true);
    if (schedules_.due(train) == nullptr) schedules_.refit(train, *schedule);
    return true;
}

// ---- what a train earns

double Trains::load_share(const Train& train) const { return std::min(1.0, train.tonnes() / train.engine->pull); }

double Trains::pull(const Train& train) const { return 1.0 - train.engine->slowdown * load_share(train); }

double Trains::fare_factor(const Engine& engine, Good good) { return good == Good::PASSENGERS ? engine.fare : 1.0; }

std::optional<Cell> Trains::destination(const Train& train) const {
    if (train.stops.size() < 2) return std::nullopt;
    std::size_t bound = train.bound_index();
    if (train.stops[bound].refuel_only) bound = static_cast<std::size_t>(train.onward(static_cast<int>(bound)));
    return train.stops[bound].cell;
}

// What came from there earns nothing, as it only goes back to that station's stockpile.
std::vector<double> Trains::cargo_worth(const Train& train) {
    const auto bound = destination(train);
    if (!bound) return std::vector<double>(train.cars().size(), 0.0);
    std::vector<Load> cargo;
    for (const Car& car : train.cars()) {
        double home = 0.0;
        for (const auto& [origin, amount] : car.origins)
            if (origin == *bound) home = amount;
        cargo.emplace_back(car.good, car.load - home);
    }
    std::vector<double> earned = trade().worth_at(*bound, cargo);
    for (std::size_t k = 0; k < earned.size(); ++k) earned[k] *= fare_factor(*train.engine, train.cars()[k].good);
    return earned;
}

std::optional<Trains::Ride> Trains::ride(const Train& train, const std::vector<double>* worth) {
    if (!destination(train)) return std::nullopt;
    const Engine& engine = *train.engine;
    Ride found{};
    double burnt = 0.0;
    if (train.path) {
        found.cells = train.path->length();
        burnt = network_.path_fuel_length(*train.path);
    } else {
        Cell here = train.leaving().cell;
        const std::vector<Cell> platforms = built().platforms(here);
        if (train.platform && std::find(platforms.begin(), platforms.end(), *train.platform) != platforms.end()) here = *train.platform;
        const Cell there = train.stops[train.bound_index()].cell;
        const auto leg = network_.route_length(here, there, runs_on(engine)), fuel = network_.fuel_length(here, there, runs_on(engine));
        if (!leg || !fuel) return std::nullopt;
        found.cells = *leg;
        burnt = *fuel;
    }
    found.cargo = sum_of(worth != nullptr ? *worth : cargo_worth(train), [](double one) { return one; });
    found.fuel = engine.cell_cost * burnt;
    const auto full = [](const Car& car) { return !car.dining && car.load >= 0.5; };
    found.loaded_cars = sum_of(train.cars(), [&](const Car& car) { return full(car) ? trip_price(car, engine) : 0.0; });
    found.empty_cars = sum_of(train.cars(), [&](const Car& car) { return full(car) ? 0.0 : trip_price(car, engine); });
    found.loaded = static_cast<int>(std::count_if(train.cars().begin(), train.cars().end(), full));
    found.empty = static_cast<int>(train.cars().size()) - found.loaded;
    return found;
}

}  // namespace rail
