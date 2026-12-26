// The streets of towns and villages, and the gardens, squares, markets and parks between their buildings, as the
// map draws them (railroads.ui.pixel: town_roads, road_surfaces, town_fillers, plots, kerbside, crossings and the
// fences of scenery). All of it follows from what is built and from the boards, so nothing is kept in a save.
#pragma once

#include <memory>
#include <optional>

#include "../game.hpp"
#include "passing.hpp"
#include "plots.hpp"
#include "squares.hpp"
#include "town_map.hpp"

namespace rail {

class Streets final : public Module {
public:
    explicit Streets(Game& game) : game_(game) {}

    void enter(Api& api) override;

    streets::Age age() const;

private:
    struct Shown;

    // Whether the map has any: roads run along the sides of hexagons.
    bool on_hexagons() const { return game_.land.grid().kind() == "hex"; }
    const streets::TownMap& now();
    // Makes ready what lies on plots and goes along roads in the age the streets are in, seen from some way round.
    void dress(double viewer);
    Value shown(const Args& args);
    void lay_ground(int cell, Shown& shown) const;
    void lay_plots(int cell, Shown& shown) const;
    void raise_fences(int cell, Shown& shown) const;
    void line_roads(int cell, Shown& shown) const;
    // On a map of squares: the town as it stands now, and what lies on the plots of one of its cells.
    const streets::SquareTown& blocks();
    void ground_square(Cell cell, Shown& shown) const;
    void lay_square(Cell cell, Shown& shown) const;
    void line_square(Cell cell, Shown& shown) const;
    bool is_free(Point at, double room) const;

    Game& game_;
    std::unique_ptr<streets::TownMap> map_;
    std::unique_ptr<streets::SquareTown> squares_;
    std::optional<streets::Plots> plots_;
    std::optional<streets::Traffic> traffic_;
    int dressed_age_ = streets::NONE;
    double viewer_ = 0.0;
};

}  // namespace rail
