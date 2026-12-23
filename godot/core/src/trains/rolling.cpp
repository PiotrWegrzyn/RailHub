#include "rolling.hpp"

#include <algorithm>

#include "../money/prices.hpp"
#include "../sums.hpp"

namespace rail {

const Rolling::Brought& Rolling::brought() const {
    if (const int year = boards_.year(); brought_.year != year)
        brought_ = {year, std::min(boards_.wagons(), generations()), boards_.mixed_cars_open()};
    return brought_;
}

int Rolling::wagon_era() const { return brought().wagons; }

bool Rolling::can_carry(const Engine& engine, const Cargo& cargo) const {
    if (cargo.mixed()) {
        if (!brought().mixed) return false;
        return std::none_of(cargo.goods.begin(), cargo.goods.end(), is_traveller) &&
               std::all_of(cargo.goods.begin(), cargo.goods.end(), [&](Good good) { return can_carry(engine, good); });
    }
    if (capacity(cargo.good(), engine) == 0.0) return false;
    return !engine.travellers_only() || is_traveller(cargo.good());
}

int Rolling::newest_generation(const Engine& engine) const { return std::min(wagon_era(), engine.top_generation); }

int Rolling::generation(const Engine& engine, int asked) const {
    const int newest = newest_generation(engine);
    return asked != 0 ? std::min(asked, newest) : newest;
}

double Rolling::capacity(Good good, const Engine& engine, bool mixed, int asked) const {
    const int built = generation(engine, asked);
    return mixed ? mixed_car_size(good, built) : car_size(good, built);
}

double Rolling::tare(Good good, const Engine& engine, int asked) const { return tare_of(good, generation(engine, asked)); }

std::vector<double> Rolling::full_cars(const Cargo& cargo, const Engine& engine, int asked) const {
    std::vector<double> found;
    for (const Good good : cargo.goods)
        found.push_back(full_tonnes(good, capacity(good, engine, cargo.mixed(), asked), generation(engine, asked)));
    return found;
}

double Rolling::most_tonnes(const Cargo& cargo, const Engine& engine, int asked) const {
    return std::ranges::max(full_cars(cargo, engine, asked));
}

double Rolling::least_tonnes(const Cargo& cargo, const Engine& engine, int asked) const {
    return std::ranges::min(full_cars(cargo, engine, asked));
}

double Rolling::stop_tonnes(const Engine& engine, const Stop& stop, bool least) const {
    const double dining = engine.express() ? tare(Good::PASSENGERS, engine) : 0.0;
    return dining + sum_of(stop.cars, [&](const Asked& one) {
               return least ? least_tonnes(one.cargo, engine, one.generation) : most_tonnes(one.cargo, engine, one.generation);
           });
}

bool Rolling::add_car(const Engine& engine, Stop& stop, const Asked& car) const {
    if (!car.cargo.mixed() && capacity(car.cargo.good(), engine, false, car.generation) == 0.0) return false;
    const double heavier = stop_tonnes(engine, stop, true) + least_tonnes(car.cargo, engine, car.generation);
    if (heavier > engine.pull + EPSILON) return false;
    return stop.add_car(car, engine.cars);
}

bool Rolling::takes_too(const Engine& engine, const Stop& stop, std::size_t index, Good good) const {
    const Cargo& cargo = stop.cars[index].cargo;
    if (cargo.takes(good) || static_cast<int>(cargo.goods.size()) >= most_mixed()) return false;
    return can_carry(engine, cargo.with(good));
}

bool Rolling::take_too(const Engine& engine, Stop& stop, std::size_t index, Good good, bool weighed) const {
    if (!takes_too(engine, stop, index, good)) return false;
    const Cargo before = stop.cars[index].cargo;
    stop.cars[index].cargo = before.with(good);
    if (weighed && stop_tonnes(engine, stop, true) > engine.pull + EPSILON) {
        stop.cars[index].cargo = before;
        return false;
    }
    return true;
}

double trip_price(const Car& car, const Engine& engine) {
    return car_trip_price(car.dining ? 0.0 : car.capacity, car.built_as(engine));
}

}  // namespace rail
