// What a station holds: goods trains brought, spare goods gathered from around it, passengers and mail
// waiting for a train, and the player's own goods reserved for their trains; and what came to it and
// went through it in each of the last months (railroads.sim.station_goods).
#pragma once

#include <map>
#include <utility>
#include <vector>

#include "../money/by.hpp"
#include "../trains/stock.hpp"

namespace rail {

using Goods = By<Good, double>;

// How much of each of some things, in the order each first came up.
template <class Key>
class Tally {
public:
    void add(const Key& key, double amount) {
        for (auto& [one, held] : held_) {
            if (one == key) {
                held += amount;
                return;
            }
        }
        held_.emplace_back(key, amount);
    }
    double of(const Key& key) const {
        for (const auto& [one, held] : held_)
            if (one == key) return held;
        return 0.0;
    }
    bool empty() const { return held_.empty(); }
    auto begin() const { return held_.begin(); }
    auto end() const { return held_.end(); }

private:
    std::vector<std::pair<Key, double>> held_;
};

using TakenFor = std::pair<Need, Good>;  // a good taken for a need

// What went through a station in a month.
struct Moved {
    Tally<Good> unloaded, loaded;  // by trains
    Tally<TakenFor> at_once, handed;  // to the buildings around, as a train unloaded it and later
    void add(const Moved& other, double share);
};

class StationStore {
public:
    StationStore() = default;
    explicit StationStore(const Value& read);
    Value value() const;

    Goods brought, stockpile, reserved;
    By<Good, Parcels> origins;  // where what trains brought came from

    // What its room is counted in: Trade::store sets both to what they are now.
    int cars = 0;
    int generation = 1;

    double car(Good good) const { return car_size(good, generation); }
    double limit(Good good) const { return cars * car(good); }
    double held(Good good) const { return stockpile[good] + brought[good] + reserved[good]; }
    double unreserved(Good good) const { return stockpile[good] + brought[good]; }
    double room(Good good) const;
    std::vector<Good> freight() const;  // of which it holds any
    std::vector<Good> waiting() const;  // passengers and mail, of which any wait
    std::optional<Good> fullest() const;  // the freight filling the most of its room

    void bring(Good good, const Parcels& parcels);
    // Puts in what a train unloaded at the station itself: what came from here goes back to the
    // stockpile, the rest waits as brought.
    void put(Cell station, Good good, Parcels parcels);
    void reserve(Good good, double amount) { reserved[good] += amount; }
    Parcels release(Good good, double amount);  // of what trains brought
    void board(Good good, double amount);       // the month's travellers in place of last month's

    Moved& moved() { return moving_; }
    const Moved& moved() const { return moving_; }
    const std::vector<Moved>& months_moved() const { return months_moved_; }  // before it, the latest last
    void count_month(Goods got);
    bool counted() const { return !months_got_.empty(); }  // whether it has stood as a month turned
    // A month on average over the last so many it counted.
    Moved went(int months) const;
    Goods came(int months, int ago = 0) const;
    Goods last_quarter() const;

private:
    std::vector<Goods> months_got_;    // the latest last
    std::vector<Moved> months_moved_;  // the latest last
    Moved moving_;
};

int storage_cars(int upgrade);              // of each good this upgrade adds, the first counted as 0
int station_cars(int level, int upgrades);  // of each good a station holds
int quarter();                              // how many months are remembered

Dict as_dict(const Goods& goods);
Goods goods_from(const Value& read);
Dict as_dict(const Tally<Good>& tally);
Dict as_dict(const Tally<TakenFor>& tally);  // by "need|good"

}  // namespace rail
