#include "calls.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <tuple>

#include "../building/building.hpp"
#include "../money/company.hpp"
#include "../money/money.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"
#include "trains.hpp"

namespace rail {

namespace {

constexpr double UNTIL_FULL = std::numeric_limits<double>::infinity();

bool choosing(const Car& car) { return !car.dining && car.load <= EPSILON; }

}  // namespace

void Calls::arrive(Train& train, const Stop& stop) {
    train.called = true;
    if (trains_.built().station_at(stop.cell) == nullptr) {
        train.status = "Its stop has no station";
        return;
    }
    const Engine& engine = *train.engine;
    const bool sand = trains_.stations().facilities(stop.cell).count(Facility::SAND_TOWER) > 0;
    if (stop.refuel_only) {
        train.sanded = sand;
        return;
    }
    Trade& trade = trains_.trade();
    const Rolling& rolling = trains_.rolling();
    StationStore& store = trade.store(stop.cell);
    std::vector<Asked> wanted;
    for (const Asked& one : stop.cars)
        if (rolling.can_carry(engine, one.cargo)) wanted.push_back(one);
    if (train.loaded_at != stop.cell) {
        for (Car& car : train.cars()) {
            if (car.load <= 0) continue;
            const double load = car.load;
            if (is_traveller(car.good)) {
                const auto there = trade.demand(stop.cell).take_in(car.good, load);
                store.moved().unloaded.add(car.good, load);
                for (const auto& [need, amount] : there) store.moved().at_once.add({need, car.good}, amount);
                const double taken = sum_of(there, [](const auto& one) { return one.second; });
                trains_.money().earn(freight_of(car.good) * taken * trade.price_factor(car.good) *
                                         Trains::fare_factor(engine, car.good) * trade.facility_pay(stop.cell, car.good),
                                     name_of(car.good));
                car.empty(load);
                trains_.company().deliver(car.good);
                continue;
            }
            const double unloaded = std::min(load, store.room(car.good));
            if (unloaded <= 0) continue;
            store.put(stop.cell, car.good, car.empty(unloaded));
            store.moved().unloaded.add(car.good, unloaded);
            trains_.company().deliver(car.good);
            trade.hand_out_now(stop.cell, car.good, unloaded);
        }
    }
    std::vector<Car> aboard;
    for (Car& car : train.cars())
        if (!car.dining) aboard.push_back(std::move(car));
    auto [kept, left] = match_cars(std::move(aboard), wanted, engine);
    // At the station that filled them what the cars it leaves held goes back into its stockpile;
    // elsewhere what did not fit into the station and no car goes on with is lost.
    if (train.loaded_at == stop.cell)
        for (Car& car : left) {
            if (car.load <= 0) continue;
            store.moved().loaded.add(car.good, -car.load);
            store.put(stop.cell, car.good, car.empty(car.load));
        }
    if (engine.express()) {
        Car dining;
        dining.good = Good::PASSENGERS;
        dining.capacity = car_size(Good::PASSENGERS, base_generation());
        dining.dining = true;
        dining.tare = rolling.tare(Good::PASSENGERS, engine);
        dining.built = rolling.generation(engine);
        kept.insert(kept.begin(), std::move(dining));
    }
    train.couple(std::move(kept));
    train.loaded_at = stop.cell;
    train.sanded = sand;
    load(train, stop);
    if (waits_for_any(train, stop) && !loaded(train, stop)) {
        train.waiting = UNTIL_FULL;
        if (train.queued == 0) train.queued = trains_.next_in_queue();
    }
}

std::optional<Cell> Calls::next_cell(const Train& train, const Stop& stop) const {
    if (train.stops.size() < 2) return std::nullopt;
    for (std::size_t k = 0; k < train.stops.size(); ++k)
        if (&train.stops[k] == &stop) return train.stops[static_cast<std::size_t>(train.onward(static_cast<int>(k)))].cell;
    return std::nullopt;
}

// Passengers and mail don't board when the next stop belongs to the same town.
bool Calls::boards(const Train& train, const Stop& stop, Good good) const {
    if (!is_traveller(good)) return true;
    const auto onward = next_cell(train, stop);
    return !onward || !trains_.trade().same_town(stop.cell, *onward);
}

bool Calls::waits_for_any(const Train& train, const Stop& stop) const {
    const std::vector<char> waited = waited_for(train, stop);
    return std::find(waited.begin(), waited.end(), 1) != waited.end();
}

// Those the stop has it wait for, of the cars it took on there: one for each it asks for that the
// train can carry.
std::vector<char> Calls::waited_for(const Train& train, const Stop& stop) const {
    std::vector<char> found(train.cars().size(), 0);
    if (!stop.waits()) return found;
    const bool all = stop.waits_for_all();
    auto asked = stop.cars.begin();
    for (std::size_t k = 0; k < found.size(); ++k) {
        if (train.cars()[k].dining) continue;
        if (all) {
            found[k] = 1;
            continue;
        }
        while (asked != stop.cars.end() && !trains_.rolling().can_carry(*train.engine, asked->cargo)) ++asked;
        if (asked == stop.cars.end()) break;
        found[k] = asked->wait;
        ++asked;
    }
    return found;
}

// The cars of a train with cars of several goods that are still empty, from the front, each with the
// goods the engine can pull it full of: on top of every car with a load, full, and of the cars ahead.
// One ahead that the train waits to fill counts as full of the heaviest of its goods that fits until
// it has chosen, one it doesn't wait for as empty.
Calls::Rooms Calls::rooms(const Train& train, const Stop& stop) const {
    Rooms found;
    const std::vector<Car>& cars = train.cars();
    if (std::none_of(cars.begin(), cars.end(), [](const Car& car) { return car.mixed(); }) ||
        std::none_of(cars.begin(), cars.end(), choosing))
        return found;
    const std::vector<char> waited = waited_for(train, stop);
    const auto full = [](const Car& car) { return car.tare + car.capacity * unit_tonnes(car.good); };
    Sum settled;
    for (const Car& car : cars)
        if (!choosing(car)) settled += car.dining ? car.tonnes() : full(car);
    double rest = train.engine->pull - settled;
    found.reserve(cars.size());
    const Rolling& rolling = trains_.rolling();
    for (std::size_t k = 0; k < cars.size(); ++k) {
        const Car& car = cars[k];
        if (!choosing(car)) continue;
        Room room{k, {}};
        double heaviest = 0.0;
        const auto weigh = [&](Good good, double tonnes) {
            if (tonnes > rest + EPSILON) return;
            room.goods.push_back(good);
            heaviest = std::max(heaviest, tonnes);
        };
        if (car.mixed())
            for (const Good good : car.mix.goods)
                weigh(good, rolling.tare(good, *train.engine, car.generation) + size(train, car, good) * unit_tonnes(good));
        else
            weigh(car.good, full(car));
        if (!room.goods.empty()) rest -= waited[k] ? heaviest : car.tare;
        found.push_back(std::move(room));
    }
    return found;
}

const Calls::Few* Calls::fitting(const Rooms& rooms, std::size_t car) {
    for (const Room& one : rooms)
        if (one.car == car) return &one.goods;
    return nullptr;
}

void Calls::leave_behind(Train& train, const Stop& stop) {
    const Rooms found = rooms(train, stop);
    if (std::none_of(found.begin(), found.end(), [](const Room& one) { return one.goods.empty(); })) return;
    std::vector<Car> kept;
    for (std::size_t k = 0; k < train.cars().size(); ++k)
        if (const auto* goods = fitting(found, k); goods == nullptr || !goods->empty()) kept.push_back(train.cars()[k]);
    train.couple(std::move(kept));
}

// What the train weighs now without the cars it leaves at the station.
double Calls::pulled(const Train& train, const Rooms& rooms) {
    return train.tonnes() - sum_of(rooms, [&](const Room& one) { return one.goods.empty() ? train.cars()[one.car].tare : 0.0; });
}

bool Calls::loaded(Train& train, const Stop& stop) {
    const Rooms found = rooms(train, stop);
    const double tonnes = pulled(train, found);
    const std::vector<char> waited = waited_for(train, stop);
    for (std::size_t k = 0; k < waited.size(); ++k) {
        const auto* goods = fitting(found, k);
        if (!waited[k] || (goods != nullptr && goods->empty())) continue;
        const Car& car = train.cars()[k];
        if (room(tonnes, car, train.engine->pull) > EPSILON && boards(train, stop, car.good)) return false;
    }
    return true;
}

bool Calls::short_of_load(Train& train, const Stop& stop) {
    look_ahead(train, stop);
    const Rooms found = rooms(train, stop);
    const double tonnes = pulled(train, found);
    const std::vector<char> waited = waited_for(train, stop);
    Tally<Good> needed;
    for (std::size_t k = 0; k < waited.size(); ++k) {
        if (!waited[k]) continue;
        const Car& car = train.cars()[k];
        const auto* goods = fitting(found, k);
        if ((goods != nullptr && goods->empty()) || !boards(train, stop, car.good)) continue;
        if (car.mixed() && goods != nullptr) {
            if (std::none_of(goods->begin(), goods->end(), [&](Good good) {
                    return spare(stop, good) >= size(train, car, good) - EPSILON;
                }))
                return true;
            continue;
        }
        const double left = room(tonnes, car, train.engine->pull);
        if (left > EPSILON) needed.add(car.good, left);
    }
    return std::any_of(needed.begin(), needed.end(),
                       [&](const auto& one) { return spare(stop, one.first) < one.second - EPSILON; });
}

std::vector<std::pair<std::size_t, std::vector<Calls::Gathered>>> Calls::gathering(Train& train) {
    std::vector<std::pair<std::size_t, std::vector<Gathered>>> found;
    if (train.waiting <= 0 || train.stops.empty()) return found;
    const Stop& stop = train.leaving();
    look_ahead(train, stop);
    const std::vector<char> waited = waited_for(train, stop);
    for (const Room& one : rooms(train, stop)) {
        const Car& car = train.cars()[one.car];
        if (!car.mixed() || one.goods.empty() || !waited[one.car]) continue;
        std::vector<Gathered> goods;
        for (const Good good : one.goods) goods.push_back({good, spare(stop, good), size(train, car, good)});
        std::stable_sort(goods.begin(), goods.end(),
                         [](const Gathered& a, const Gathered& b) { return a.there / a.fills > b.there / b.fills; });
        found.emplace_back(one.car, std::move(goods));
    }
    return found;
}

void Calls::look_over(const Train& train, const Stop& stop, std::vector<char>& waited, std::vector<char>& left) const {
    waited = waited_for(train, stop);
    if (std::ranges::find(waited, 1) == waited.end()) return;
    for (const Room& one : rooms(train, stop)) left[one.car] = one.goods.empty();
}

std::pair<std::vector<Car>, std::vector<Car>> Calls::match_cars(std::vector<Car> cars, const std::vector<Asked>& wanted,
                                                                const Engine& engine) const {
    const Rolling& rolling = trains_.rolling();
    std::stable_sort(cars.begin(), cars.end(), [](const Car& a, const Car& b) { return a.load > b.load; });
    std::vector<Car> kept;
    for (const auto& [cargo, asked, wait] : wanted) {
        const auto same = std::find_if(cars.begin(), cars.end(),
                                       [&](const Car& one) { return one.cargo() == cargo && one.generation == asked; });
        Car car;
        if (same != cars.end()) {
            car = std::move(*same);
            cars.erase(same);
        } else {
            car.good = cargo.good();
            if (cargo.mixed()) car.mix = cargo;
            car.generation = asked;
        }
        car.capacity = rolling.capacity(car.good, engine, cargo.mixed(), asked);
        car.tare = rolling.tare(car.good, engine, asked);
        car.built = rolling.generation(engine, asked);
        kept.push_back(std::move(car));
    }
    return {std::move(kept), std::move(cars)};
}

void Calls::load(Train& train, const Stop& stop) {
    look_ahead(train, stop);
    StationStore& store = trains_.trade().store(stop.cell);
    const double most = train.engine->pull;
    Rooms found = rooms(train, stop);
    double tonnes = pulled(train, found);
    const std::vector<char> waited = waited_for(train, stop);
    const auto weigh = [&] {
        found = rooms(train, stop);
        tonnes = pulled(train, found);
    };
    for (std::size_t k = 0; k < train.cars().size(); ++k) {
        Car& car = train.cars()[k];
        if (car.dining) continue;
        if (const auto* goods = fitting(found, k)) {
            if (goods->empty()) continue;
            if (car.mixed()) {
                if (!pick_load(train, stop, car, waited[k], *goods)) continue;
                tonnes = pulled(train, found);
            }
        }
        if (!boards(train, stop, car.good)) continue;
        double left = held(stop, car.good);
        if (left <= 0) continue;
        left -= ahead(car.good);
        for (Goods* from : {&store.reserved, &store.stockpile}) {
            const double take = std::min({room(tonnes, car, most), (*from)[car.good], left});
            if (take <= 0) continue;
            left -= take;
            car.fill({{stop.cell, take}});
            (*from)[car.good] -= take;
            store.moved().loaded.add(car.good, take);
            weigh();
        }
        const double spare = store.brought[car.good] - trains_.trade().demand(stop.cell).monthly_want(car.good);
        const double transfer = std::min({room(tonnes, car, most), spare, left});
        if (transfer > 0) {
            car.fill(store.release(car.good, transfer));
            store.moved().loaded.add(car.good, transfer);
            weigh();
        }
    }
}

Tally<Good> Calls::room_for(Train& train, const Stop& stop) {
    const Rooms found = rooms(train, stop);
    const double tonnes = pulled(train, found);
    Tally<Good> more;
    for (std::size_t k = 0; k < train.cars().size(); ++k) {
        const Car& car = train.cars()[k];
        const auto* goods = fitting(found, k);
        if (car.dining || (goods != nullptr && goods->empty()) || is_traveller(car.good)) continue;
        const double left = room(tonnes, car, train.engine->pull);
        if (left > EPSILON) more.add(car.good, left);
    }
    return more;
}

// How much more a car takes: up to its capacity, and no more than its engine pulls behind a train
// weighing so much.
double Calls::room(double tonnes, const Car& car, double most) {
    return std::min(car.capacity - car.load, std::max(0.0, most - tonnes) / unit_tonnes(car.good));
}

double Calls::size(const Train& train, const Car& car, Good good) const {
    return trains_.rolling().capacity(good, *train.engine, car.mixed(), car.generation);
}

// The trains waiting to load at a stop since before this one: theirs first, so that one fills up
// before the next gets any.
void Calls::look_ahead(const Train& train, const Stop& stop) {
    looking_ = &train;
    looking_at_ = stop.cell;
    found_waiting_ = false;
}

void Calls::find_waiting() {
    found_waiting_ = true;
    ahead_.clear();
    ahead_of_ = By<Good, double>(-1.0);
    const Train& train = *looking_;
    for (const auto& one : trains_.all()) {
        const Train& other = *one;
        if (other.waiting <= 0 || &other == &train || other.loaded_at != looking_at_) continue;
        if (train.queued != 0 && other.queued >= train.queued) continue;
        Rooms found = rooms(other, other.leaving());
        const double tonnes = pulled(other, found);
        ahead_.push_back({&other, std::move(found), tonnes});
    }
}

double Calls::ahead(Good good) {
    if (!found_waiting_) find_waiting();
    double& known = ahead_of_[good];
    if (known < 0)
        known = sum_of(ahead_, [&](const Waiting& one) { return takes(one, one.train->leaving(), good); });
    return known;
}

// How much more of a good a train waiting at a stop can take, an empty car of several goods counting
// as one for each of those it may still choose.
double Calls::takes(const Waiting& waiting, const Stop& stop, Good good) const {
    const Train& train = *waiting.train;
    double more = 0.0;
    for (std::size_t k = 0; k < train.cars().size(); ++k) {
        const Car& car = train.cars()[k];
        const auto* goods = fitting(waiting.rooms, k);
        if (car.dining || (goods != nullptr && goods->empty())) continue;
        if (goods != nullptr && car.mixed())
            more += std::find(goods->begin(), goods->end(), good) != goods->end() ? size(train, car, good) : 0.0;
        else if (car.good == good)
            more += car.capacity - car.load;
    }
    if (more == 0.0 || !boards(train, stop, good)) return 0.0;
    return std::min(more, std::max(0.0, train.engine->pull - waiting.tonnes) / unit_tonnes(good));
}

double Calls::spare(const Stop& stop, Good good) {
    const double there = held(stop, good);
    return there > 0 ? std::max(0.0, there - ahead(good)) : 0.0;
}

// How much of a good trains can take at a stop: the goods reserved for trains there, its stockpile,
// and what trains brought that the buildings around it have no use for this month.
double Calls::held(const Stop& stop, Good good) {
    const StationStore& store = trains_.trade().store(stop.cell);
    const double brought = store.brought[good] - trains_.trade().demand(stop.cell).monthly_want(good);
    return store.reserved[good] + store.stockpile[good] + std::max(0.0, brought);
}

// Sets an empty car of several to the good a full car of would earn the most at the next stop; if
// none would earn anything there, the one there is most of here. For a car the train waits to fill
// only goods the station holds enough of count, and one it has no more room for goes before one
// nearly filling its room there, and that before the rest.
bool Calls::pick_load(Train& train, const Stop& stop, Car& car, bool full, const Few& goods) {
    static const double NEARLY_FULL = table("calls", "NEARLY_FULL").real();
    const auto destination = next_cell(train, stop);
    using Rank = std::tuple<int, double, double>;
    std::optional<std::pair<Rank, Good>> best;
    for (const Good good : goods) {
        const double capacity = size(train, car, good), there = spare(stop, good);
        const double amount = std::min(capacity, there);
        if (amount <= EPSILON || (full && amount < capacity - EPSILON)) continue;
        double worth = 0.0;
        if (destination && *destination != stop.cell)
            worth = trains_.trade().worth_at(*destination, {{good, amount}}).front();
        int pressing = 0;
        if (full) {
            const double limit = trains_.trade().store(stop.cell).limit(good);
            pressing = (there >= limit * NEARLY_FULL - EPSILON) + (there >= limit - EPSILON);
        }
        const Rank rank = {pressing, worth, amount};
        if (!best || rank > best->first) best = {rank, good};
    }
    if (!best) return false;
    car.good = best->second;
    car.capacity = size(train, car, car.good);
    car.tare = trains_.rolling().tare(car.good, *train.engine, car.generation);
    return true;
}

}  // namespace rail
