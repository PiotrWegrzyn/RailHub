// Which cars an engine takes now: how big and heavy they are by the wagons the era has brought, and
// how many of a stop's it can pull (railroads.sim.railway).
#pragma once

#include <vector>

#include "../money/boards.hpp"
#include "train.hpp"

namespace rail {

class Rolling {
public:
    explicit Rolling(const Boards& boards) : boards_(boards) {}

    int wagon_era() const;  // the newest generation of wagons there is
    // Whether an engine takes cars of a good: expresses and regional units only passengers and mail,
    // cars of several goods once they have come, and nothing before its first wagons.
    bool can_carry(const Engine& engine, const Cargo& cargo) const;
    bool can_mix(const Engine& engine, Good good) const;  // in a car of several

    int newest_generation(const Engine& engine) const;
    // The one asked for if older, else the newest; 0 asks for that.
    int generation(const Engine& engine, int asked = 0) const;
    double capacity(Good good, const Engine& engine, bool mixed = false, int asked = 0) const;
    double tare(Good good, const Engine& engine, int asked = 0) const;

    // What a full car weighs: one of several goods as much as with the heaviest of them, or lightest.
    double most_tonnes(const Cargo& cargo, const Engine& engine, int asked = 0) const;
    double least_tonnes(const Cargo& cargo, const Engine& engine, int asked = 0) const;
    // What a train would weigh leaving a stop with every one of its cars full.
    double stop_tonnes(const Engine& engine, const Stop& stop, bool least = false) const;

    // Adds a car to a stop's if the engine has room for one more and can still pull them all full.
    bool add_car(const Engine& engine, Stop& stop, const Asked& car) const;
    // Whether a stop's car can take a good too, as a car of several, and lets it; with `weighed` only
    // if the engine can still pull all the stop's cars full.
    bool takes_too(const Engine& engine, const Stop& stop, std::size_t index, Good good) const;
    bool take_too(const Engine& engine, Stop& stop, std::size_t index, Good good, bool weighed = true) const;

private:
    std::vector<double> full_cars(const Cargo& cargo, const Engine& engine, int asked) const;
    // What the boards of a year brought, asked for many times a frame.
    struct Brought {
        int year = -1;
        int wagons = 0;
        bool mixed = false;
    };
    const Brought& brought() const;

    const Boards& boards_;
    mutable Brought brought_;
};

// What a car costs each time its train leaves a stop.
double trip_price(const Car& car, const Engine& engine);

}  // namespace rail
