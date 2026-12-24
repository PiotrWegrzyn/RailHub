// The lines of buildings that grow (railroads.sim.ladders, ladder_types, breeding): the kinds of each, one step
// after another, the land it grows on, what draws it and keeps it away, and how it merges and rises.
#pragma once

#include <array>
#include <map>
#include <optional>
#include <utility>
#include <vector>

#include "../constructions.hpp"
#include "../names.gen.hpp"

namespace rail {

// How the land changes a line's chances (railroads.sim.surroundings.Land): each weight multiplies them.
struct LandRules {
    std::array<double, count_of<Vegetation>> vegetation;
    std::array<double, count_of<Relief>> relief;
    std::array<double, count_of<Temperature>> temperature;
    std::array<double, count_of<Terrain>> water;
    bool minor_rivers = true, forest_edge = false, forest_share = false;
    double beside_mountains = 1.0, inland_plain = 1.0;
    int least_forest_nearby = 0;
    std::optional<double> most_latitude;
    std::optional<std::array<double, 4>> region;  // west, east, south, north
    bool follows_forests = false;  // whether it weighs otherwise as forests come and go, in the cell or beside it
};
double weigh(const LandRules& rules, const Land& land, Cell cell);

struct Merge {
    int needed = 0, pulled_down = 0;
    BuildingKind into{};
};
struct Rise {
    BuildingKind into{};
    int people = 0;
    bool only_one = false;
};

struct Line {
    int number = 0;
    std::vector<BuildingKind> kinds;
    int ground = 0;  // which of grounds() it grows on
    double base = 0.0, own_pull = 0.0;  // in CHANCE_UNITs
    std::vector<std::pair<Points, int>> needs;  // points nearby
    std::map<BuildingKind, Merge> merges;
    std::map<BuildingKind, Rise> rises;
    std::optional<int> most_per_cell, most_nearby, apart, crowded_at, land_cells_each;
    bool one_per_cell = false, skyscrapers = false;
    int from_year = 0;
    std::optional<int> starving_years;

    BuildingKind first() const { return kinds.front(); }
    bool has(BuildingKind kind) const;
    const LandRules& land() const;
};
const std::vector<Line>& lines();
const std::vector<LandRules>& grounds();  // the different lands lines grow on
const Line* line_of(BuildingKind kind);

// What is summed up around cells, by row: each kind of points by its own number, and after those the points of the
// lines whose buildings draw others apart from the rest of their kind of points.
int point_rows();
std::optional<int> row_of_line(BuildingKind kind);  // of the line it stands on, where that draws others
using Weights = std::vector<std::pair<int, double>>;  // by row

// How a line's buildings come up (railroads.sim.breeding.Breeding), its chances a month.
struct Breeding {
    double spawn = 0.0, pull = 0.0;
    // What draws it and what keeps it away, in the cell and those beside it, and in the ring past them.
    Weights drawn_near, drawn_far, shunned_near, shunned_far;
    double each_served = 1.0;  // what each served point of its own buildings in a cell counts
    // Homes: they breed by the served people there, and what draws them and keeps them away scales that too.
    bool homes = false;
};
const Breeding& breeding_of(const Line& line);

bool is_undying(BuildingKind kind);
int dies_after(BuildingKind kind);  // months of starving on end
bool is_key(BuildingKind kind);
bool is_pit(BuildingKind kind);  // breeds into the cells beside its own

}  // namespace rail
