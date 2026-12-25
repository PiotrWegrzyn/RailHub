// How the lots of a game lie on the map of its place, and how much of them is land (railroads.sim.lots).
#pragma once

#include <memory>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "../building/lot.hpp"
#include "place_map.hpp"

namespace rail::places {

// The lots a game starts on: seven hexagons, one with the six round it, or three rows of three squares on a grid of
// squares.
std::set<Lot> start_lots(const Grid& grid);

class LotPlan {
public:
    LotPlan(double radius, Cell middle, std::shared_ptr<const Grid> grid) : radius_(radius), middle_(middle), grid_(std::move(grid)) {}
    // Of a new game on a place: round where a start map says, or round the middle of a random one.
    static LotPlan of_new_game(const std::string& map, const PlaceMap& place);

    // Of each lot in cell units: from its middle to a corner of a hexagon, or to a side of a square.
    double radius() const { return radius_; }
    bool squares() const { return grid_->edge_normals().size() == 4; }
    Cell middle() const { return middle_; }    // the cell of the place's map that lot 0, 0 is centred on

    // On the plane of the place's map.
    Point centre(Lot lot) const;
    std::vector<Point> corners(Lot lot) const;  // clockwise from the upper right one
    Lot lot_at(Point point) const;
    Cell cell_at(Lot lot) const;  // the cell of the place's map in its middle
    // The smallest window holding every cell of these lots, from an even row.
    Window window_of(const std::set<Lot>& lots) const;
    std::vector<Lot> lots_in(Window window) const;  // of each of its cells

    // The map of a game on these lots as nobody lives there, the rest of it locked.
    Land land_of(const std::set<Lot>& owned, const PlaceMap& place) const;
    double land_share(Lot lot, const PlaceMap& place) const;
    // Those sharing a side with one of these that have land enough to be sold, in order.
    std::vector<Lot> offers(const std::set<Lot>& owned, const PlaceMap& place) const;

private:
    Point origin() const;  // the middle of lot 0, 0

    double radius_;
    Cell middle_;
    std::shared_ptr<const Grid> grid_;
};

}  // namespace rail::places
