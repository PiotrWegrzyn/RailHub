// The land around the map, sold a lot at a time (railroads.sim.lots). Lots are big hexagons laid over the map
// of the game's place, point up like its cells and numbered by axial steps from the one in its middle; any
// that shares a side with the player's land can be bought. The game's map covers the smallest rectangle of
// cells round the player's lots, and its cells in other lots are locked. The place itself, and each lot as it
// comes when it is bought, are read from a file (tools/godot/places.py), as the world doesn't grow here.
#pragma once

#include <compare>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "../constructions.hpp"
#include "place_names.hpp"

namespace rail {

struct Lot {
    int q = 0, r = 0;
    auto operator<=>(const Lot&) const = default;
};
Value as_value(Lot lot);
Lot lot_from(const Value& read);

// A part of the place's map: its top row and left column there, and how many of each.
struct Window {
    int top = 0, left = 0, rows = 0, cols = 0;
};

class Lots {
public:
    explicit Lots(const Land& land) : land_(land) {}  // the game's map
    void load(const Value& read);  // nothing for a game on a map of its own
    Value start() const;

    bool any() const { return radius_ > 0; }
    int bought() const { return bought_; }
    double price() const;  // of the next lot
    const std::string& place() const { return place_; }  // the name of its file
    bool known() const;    // whether the file is there

    // The lots shown around the map and in its gaps, and whether each is for sale; none without the file.
    const std::vector<std::pair<Lot, bool>>& shown() const;
    bool for_sale(Lot lot) const;

    // Where a lot lies on the game's map, in cell units: its corners clockwise from the upper right one, its
    // middle and the cell there.
    std::vector<Point> corners(Lot lot) const;
    Point middle(Lot lot) const;
    Cell middle_cell(Lot lot) const;

    // The land around, and what each of its cells is.
    enum class Whose { PLAYER, SHOWN, NOBODY };
    struct Around {
        Land land;
        int top = 0, left = 0;  // how many rows and columns above and left of the game's map it begins
        std::vector<Whose> whose;
    };
    Around around() const;

    // The game's land with a lot more on it, how far down and right the map it has now lies there, what comes up
    // on the lot and the places stations there are named after.
    struct Bought {
        Land land;
        int rows = 0, cols = 0;
        std::vector<Building> buildings;
        std::vector<Place> names;
    };
    Bought buy(Lot lot);

private:
    Point centre(Lot lot) const;  // on the plane of the place's map, as the next three
    std::vector<Point> outline(Lot lot) const;
    Lot lot_at(Point point) const;
    // The smallest holding every cell of these lots, from an even row; the game's map is that of the player's.
    Window window_of(const std::set<Lot>& lots) const;
    std::vector<Lot> lots_in(Window window) const;  // of each of its cells
    Point on_map(Point point) const;
    const Value* in_file(Lot lot) const;
    // A window of the place: the game's map as it is now, the rest as nobody lives on it, but for a lot that is
    // `fresh`, as that comes; what is not the player's `own` is locked.
    Land laid_out(Window window, const std::set<Lot>& own, const Lot* fresh = nullptr) const;

    const Land& land_;
    double radius_ = 0.0;  // of each lot, from its middle to a corner, in cell units
    Cell middle_;          // of the place's map, that the lot in the middle is centred on
    std::set<Lot> owned_;
    int bought_ = 0;
    std::string place_;
    mutable std::optional<std::vector<std::pair<Lot, bool>>> shown_;
};

}  // namespace rail
