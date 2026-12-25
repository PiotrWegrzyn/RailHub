// The map of a game's place, without an edge (railroads.mapgen.place_map): the place's own map in the middle, a
// baked one or that of a random place, and round it the real world, made by the same rules a piece at a time as
// far as it is asked for. Rows and columns are those of the place's own map, below nought too.
#pragma once

#include <map>
#include <memory>
#include <optional>
#include <string>
#include <utility>

#include "../building/lot.hpp"
#include "../land.hpp"
#include "making.hpp"
#include "world.hpp"

namespace rail::places {

class PlaceMap {
public:
    // With the world round it that the seed of its forests goes on in, or the sea.
    explicit PlaceMap(Land middle, const World* world = nullptr, std::int64_t seed = 0) : middle_(std::move(middle)), world_(world), seed_(seed) {}

    const Land& middle() const { return middle_; }  // the place's own map
    Bounds bounds_of(Window window) const;
    // The land there as nobody lives on it. The window begins on an even row, so that every cell keeps its
    // neighbours.
    Land window(Window window) const;

private:
    using Piece = std::pair<int, int>;  // the row and column of a square in a net laid from the first cell of the map

    const Layers* piece(Piece at) const;  // nothing past the world's files, where the sea is
    std::optional<Layers> make(Piece at) const;

    Land middle_;
    const World* world_;
    std::int64_t seed_;
    mutable std::map<Piece, std::optional<Layers>> pieces_;
    mutable std::optional<double> forests_from_;
};

// A start map by its key, as the table maps has it: its title, where a game begins on it and so on.
const Value& start_map(const std::string& key);
// What a random place goes by instead, and where it lies by the game's seed.
inline constexpr const char* ANYWHERE = "world";
// The made-up place of the tutorial, with nothing but the sea round it.
inline constexpr const char* TUTORIAL = "tutorial";
Bounds random_place(std::int64_t seed);
// The place a game is played on: a start map by its key, or ANYWHERE by the game's seed, on a grid of hexagons or of
// squares (Grid::kind). The last one is kept, so that asking again costs nothing.
inline constexpr const char* HEXAGONS = "hex";
std::shared_ptr<const PlaceMap> place_map(const std::string& map, std::int64_t seed, const std::string& kind = HEXAGONS);

// What tools/godot/land_apart.py compares of a new game's place: the land so many rings of lots round it, the lots
// on offer, and the places near with the one a station in each cell is named after.
Value place_told(const std::string& map, std::int64_t seed, int rings);

}  // namespace rail::places
