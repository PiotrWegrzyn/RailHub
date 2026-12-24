// The land around the map, sold a lot at a time (railroads.sim.lots). Any lot that shares a side with the player's land
// and has land enough can be bought. The game's map covers the smallest rectangle of cells round the player's lots, and
// its cells in other lots are locked. What lies round it is the land of the game's place (places/).
#pragma once

#include <cstdint>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "../land.hpp"
#include "lot.hpp"

namespace rail {

namespace places {
class LotPlan;
class PlaceMap;
}  // namespace places

class Lots {
public:
    explicit Lots(const Land& land) : land_(land) {}  // the game's map
    void load(const Value& read);  // nothing for a game on a map of its own
    Value start() const;

    bool any() const { return plan_ != nullptr; }
    int bought() const { return bought_; }
    double price() const;  // of the next lot

    // The lots shown around the map and in its gaps, and whether each is for sale.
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

    // A lot as nobody lives on it, on the smallest map of its own with the rest of that locked.
    Land bare(Lot lot) const;
    // The game's land with a lot more on it, as it has grown on that map: how far down and right the map the game has
    // now lies there and how far the lot's, and which cells there are the lot's.
    struct Bought {
        Land land;
        int rows = 0, cols = 0;
        int lot_rows = 0, lot_cols = 0;
        std::set<Cell> cells;
    };
    Bought buy(Lot lot, const Land& grown);

private:
    Point on_map(Point point) const;  // from the plane of the place's map
    const places::PlaceMap& place() const;
    // A window of the place: the game's map as it is now, the rest as nobody lives on it; what is not the player's
    // `own` is locked.
    Land laid_out(Window window, const std::set<Lot>& own) const;

    const Land& land_;
    std::shared_ptr<const places::LotPlan> plan_;
    std::set<Lot> owned_;
    int bought_ = 0;
    std::string map_;
    std::int64_t seed_ = 0;
    mutable std::shared_ptr<const places::PlaceMap> place_;
    mutable std::optional<std::vector<std::pair<Lot, bool>>> shown_;
};

}  // namespace rail
