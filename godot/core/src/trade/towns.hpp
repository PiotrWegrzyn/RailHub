// The towns on the map (railroads.sim.towns): every cell whose buildings send passengers belongs to
// one, numbered from 1. What goes up takes the town sending the most passengers beside it, and every
// other town there joins that one whole; the banks of a narrow river count as next to each other.
#pragma once

#include <map>
#include <vector>

#include "../constructions.hpp"

namespace rail {

class Towns {
public:
    Towns(const Land& land, const Constructions& built) : land_(land), built_(built) {}

    // Without a town for any cell, the busiest cells take theirs first, as if each went up then.
    void load(const Value& read);
    Value value() const;

    void follow() const;  // counts what went up and came down since it last did
    int at(Cell cell) const;  // 0 for none
    // The town sending the most passengers from these cells, 0 for none.
    int most_in(const std::vector<Near>& cells) const;
    struct Town {
        std::vector<Cell> cells;
        double sends = 0.0;  // passengers a month
    };
    std::map<int, Town> all() const;

private:
    struct Place {
        int town = 0;
        double sends = 0.0;  // passengers a month
    };
    double sent_from(Cell cell) const;
    // Buildings sending so many passengers go up in a cell, or come down with fewer than none.
    void add(Cell cell, double passengers) const;
    void paint_around(Cell cell) const;
    void settle();
    std::vector<Cell> reached_from(Cell cell) const;

    const Land& land_;
    const Constructions& built_;
    mutable std::map<Cell, Place> places_;
    mutable int next_ = 1;
    mutable int version_ = -1;
};

}  // namespace rail
