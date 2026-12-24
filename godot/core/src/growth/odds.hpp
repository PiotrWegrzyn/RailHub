// How likely each line of buildings is to come up in each cell in a month, and how fast it breeds there
// (railroads.sim.growth, breeding, surroundings): by the land, by what stands around and by how satisfied its own
// buildings are. Nothing here puts anything up: what is done with the chances is growth.hpp's.
#pragma once

#include <optional>
#include <vector>

#include "../land.hpp"
#include "lines.hpp"
#include "census.hpp"

namespace rail {

class Odds {
public:
    Odds(const Land& land, Census& tally);

    // Works everything out from the land and the tally.
    void begin();
    // Buildings of a kind came up in a cell or went, which the tally has counted.
    void built(int flat, BuildingKind kind, int many);
    // The buildings of each cell and kind that had a month of trade, times the square of their satisfaction: all
    // served points anew, by the buildings standing now. The highest chances are found anew.
    struct Served {
        int flat = 0;
        BuildingKind kind{};
        double share = 0.0;
    };
    void serve(const std::vector<Served>& month);
    // Forests came or went in these cells.
    void forests_changed(const std::vector<int>& cells);
    void find_highest();

    // The chance of a turn on the line in a cell this month, whatever it needs around it and what the player owns.
    double chance(const Line& line, int flat) const { return chances_[at(line)][static_cast<std::size_t>(flat)]; }
    double highest(const Line& line) const { return highest_[at(line)]; }
    // The chance of its first coming up there, without breeding.
    double coming_up(const Line& line, int flat) const;
    double land(const Line& line, int flat) const { return grounds_[static_cast<std::size_t>(line.ground)].weights[static_cast<std::size_t>(flat)]; }
    // Every cell its land allows, in order, with some that closed since.
    const std::vector<int>& cells(const Line& line) const { return grounds_[static_cast<std::size_t>(line.ground)].cells; }
    // The points of a kind the buildings of a cell give, each times the square of how satisfied it was last month.
    double served(Points points, int flat) const { return served_[static_cast<std::size_t>(points)][static_cast<std::size_t>(flat)]; }

    // What can't be worked out again: the served points, the highest chances and the closed cells still listed.
    void load(const Value& read);
    Value value() const;

private:
    // The points around weighed one way: rows of the tally's sums, whole, close or the far ones counted FAR_SHARE.
    struct Term {
        enum Sum { WHOLE, CLOSE, WEIGHED } sum;
        int row;
        double weight;
        bool operator==(const Term&) const = default;
    };
    using Way = std::vector<Term>;
    struct Ground {
        std::vector<double> weights;
        std::vector<int> cells;
    };
    struct Chances {
        double spawn = 0.0, pull = 0.0;
        int drawn = 0, shunned = -1;  // of ways_
        int served = 0;               // a row of served_
        double each_served = 1.0;
        bool homes = false;
        int ground = 0;
    };

    static std::size_t at(const Line& line) { return static_cast<std::size_t>(line.number); }
    int way_of(const Weights& near, const Weights& far);
    double weighed(int way, int flat) const;
    double doublings(int way, int flat) const;
    double ground_weight(int ground, int flat) const;
    void reckon(int flat, const std::vector<int>& lines, bool raises);

    const Land& land_;
    Census& tally_;
    std::vector<Way> ways_;
    std::vector<Chances> rules_;             // by line
    std::vector<std::vector<int>> touched_;  // by row of the tally: the lines its points around draw or keep away
    std::vector<std::vector<int>> bred_;     // by row of served_: the lines that breeds
    std::vector<int> all_;
    std::vector<Ground> grounds_;
    std::vector<std::vector<double>> chances_;
    std::vector<std::vector<double>> served_;  // by kind of points, then by line
    std::vector<double> highest_;
    std::vector<std::vector<int>> served_cells_;  // of each row, that hold any
    std::vector<double> kept_;  // the doublings of each way in the cell worked on, and which cell that was
    std::vector<int> kept_at_;
    int now_ = 0;
};

}  // namespace rail
