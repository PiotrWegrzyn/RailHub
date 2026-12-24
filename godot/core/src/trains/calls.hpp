// A train calling at a station (railroads.sim.calls): it unloads every car, swaps them for the stop's
// and fills those, and waits until those it is told to wait for are full. An empty car of several
// goods takes the one that would earn the most at the next stop, or, if the train waits to fill it,
// first the one its station has no more room for.
#pragma once

#include <array>
#include <optional>
#include <utility>
#include <vector>

#include "../money/by.hpp"
#include "../trade/store.hpp"
#include "train.hpp"

namespace rail {

class Trains;

class Calls {
public:
    explicit Calls(Trains& trains) : trains_(trains) {}

    void arrive(Train& train, const Stop& stop);
    // Tops each car up from the goods reserved for the player's trains at the stop, then from its
    // stockpile, then with what trains brought that the buildings around have no use for; only what
    // is left past the trains waiting there since before it.
    void load(Train& train, const Stop& stop);
    // Whether every car the train waits to fill is full or can take no more there.
    bool loaded(Train& train, const Stop& stop);
    // Whether the station holds too little to fill the cars the train waits to fill.
    bool short_of_load(Train& train, const Stop& stop);
    bool waits_for_any(const Train& train, const Stop& stop) const;
    // Uncouples the cars a train setting off leaves at the station, as its engine can't pull them
    // full on top of the others.
    void leave_behind(Train& train, const Stop& stop);
    // How much more of each good the train's cars can take on at a stop; passengers and mail aside.
    Tally<Good> room_for(Train& train, const Stop& stop);

    // The empty cars of several goods a train stands waiting to fill: for each of their goods how
    // much of it there is and how much fills the car, the nearest to it first.
    struct Gathered {
        Good good;
        double there;
        double fills;
    };
    std::vector<std::pair<std::size_t, std::vector<Gathered>>> gathering(Train& train);

    // Which of its cars a train standing at a stop waits to fill, and which stay behind there; those of
    // a train that waits for none are all left out.
    void look_over(const Train& train, const Stop& stop, std::vector<char>& waited, std::vector<char>& left) const;

    // Where the cars taken on at a stop are bound: the next that isn't only for refuelling.
    std::optional<Cell> next_cell(const Train& train, const Stop& stop) const;
    bool boards(const Train& train, const Stop& stop, Good good) const;

private:
    // Some of the goods of a car of several.
    struct Few {
        std::array<Good, 4> goods{};
        std::size_t count = 0;
        void push_back(Good good) { goods.at(count++) = good; }
        bool empty() const { return count == 0; }
        const Good* begin() const { return goods.data(); }
        const Good* end() const { return goods.data() + count; }
    };
    // A car still choosing what to take, with those of its goods the engine can pull it full of.
    struct Room {
        std::size_t car;
        Few goods;
    };
    using Rooms = std::vector<Room>;

    std::vector<char> waited_for(const Train& train, const Stop& stop) const;  // by car
    Rooms rooms(const Train& train, const Stop& stop) const;
    static const Few* fitting(const Rooms& rooms, std::size_t car);
    static double pulled(const Train& train, const Rooms& rooms);
    static double room(double tonnes, const Car& car, double most);
    double size(const Train& train, const Car& car, Good good) const;
    // A train waiting to load at a stop, with what it has room for; its cars don't change while another
    // one loads.
    struct Waiting {
        const Train* train;
        Rooms rooms;
        double tonnes;
    };
    // Looks at a train about to load at a stop: what `held`, `ahead` and `spare` tell from now on is of it.
    void look_ahead(const Train& train, const Stop& stop);
    void find_waiting();
    double ahead(Good good);
    double takes(const Waiting& waiting, const Stop& stop, Good good) const;
    double unwanted(Good good);
    double held(Good good);
    double spare(Good good);
    bool pick_load(Train& train, const Stop& stop, Car& car, bool full, const Few& goods);
    // The wanted cars, each the fullest car of its cargo and generation or else a new one, and those
    // left over.
    std::pair<std::vector<Car>, std::vector<Car>> match_cars(std::vector<Car> cars, const std::vector<Asked>& wanted,
                                                             const Engine& engine) const;

    Trains& trains_;
    const Train* looking_ = nullptr;
    Cell looking_at_;
    StationStore* store_ = nullptr;
    By<Good, double> want_;  // what the buildings around want of each good a month, once asked for
    bool found_waiting_ = false;
    std::vector<Waiting> ahead_;  // those waiting since before the train looked at last
    By<Good, double> ahead_of_;   // what they can take of each good, once asked for
};

}  // namespace rail
