// Everything of the streets of a map that hangs together, as what is built stands now: the roads and what they
// are surfaced with, what the sixths of every town cell hold, and where track crosses the roads. Whatever stands on
// a plot or goes along a road follows from it for each cell alone.
#pragma once

#include <deque>
#include <optional>
#include <unordered_map>
#include <vector>

#include "../building/stations.hpp"
#include "crossings.hpp"
#include "hexes.hpp"
#include "passing.hpp"
#include "rails.hpp"
#include "roads.hpp"
#include "town.hpp"

namespace rail::streets {

// What the streets are like: which of their ages they are in, by who and what goes along them, and whether those
// of towns are asphalt.
struct Age {
    int age = 0;
    bool motoring = false;
    bool operator==(const Age&) const = default;
};

class TownMap {
public:
    TownMap(const Constructions& built, const Land& land, const Stations& stations);
    TownMap(const TownMap&) = delete;
    TownMap& operator=(const TownMap&) = delete;

    // Brings it up to what stands on the map now, in an age of the streets.
    void follow(Age age);

    const Hexes& hexes() const { return hexes_; }
    const Sixths& sixths(int cell) const { return town_.sixths(cell); }
    const Standings& standing(int cell) const { return standing_[static_cast<std::size_t>(cell)]; }
    Surface surface(int edge) const { return edge == NONE ? NO_ROAD : surfaces_[static_cast<std::size_t>(edge)]; }
    Road road(int edge) const;
    const Rails& rails() const { return *rails_; }
    const Crossings& crossings() const { return *crossings_; }

    // The cells of which anything shown may be otherwise than at a version of what is built, or nothing where
    // that is too long ago to know or the streets came to another age since. They may do that while nothing is built:
    // at that version only the age they were `seen` in tells whether it was before or after.
    std::optional<std::vector<int>> changed_since(int version, std::optional<Age> seen = {}) const;

private:
    std::uint64_t print(int cell) const;
    std::vector<std::uint64_t> prints() const;

    const Constructions& built_;
    const Land& land_;
    const Stations& stations_;
    Hexes hexes_;
    std::vector<char> on_land_;
    Town town_;
    Roads roads_;
    std::optional<Rails> rails_;
    std::optional<Crossings> crossings_;
    Age age_;
    int version_ = NONE, railway_version_ = NONE;
    std::vector<Standings> standing_;
    std::vector<int> cells_;  // those with something in them
    std::vector<Surface> surfaces_;
    // How every station looks that keeps the streets round it clear, by its cell, as a number.
    std::unordered_map<int, std::uint64_t> houses_;

    // What everything shown of each cell follows from, as a number, and the cells it changed for with each version
    // worked out, as far back as the first that is known.
    struct Change {
        int version = 0;
        std::vector<int> cells;
    };
    std::vector<std::uint64_t> prints_;
    std::deque<Change> changes_;
    int known_from_ = 0;
    int turned_at_ = NONE;  // the version the streets came to this age at, if they were looked at in the last one at it too
};

}  // namespace rail::streets
