#include "fences.hpp"

#include <algorithm>
#include <cmath>
#include <iterator>
#include <map>
#include <numbers>
#include <optional>
#include <tuple>

#include "../building/spots.hpp"
#include "../money/by.hpp"
#include "../tables.hpp"
#include "../trains/sheds.hpp"

namespace rail::streets {

namespace {

struct Rules {
    Rules() : style(NONE), rarity(NONE) {
        std::map<std::string, int> styles;
        for (const Value& one : table("streets", "fences")["STYLES"].list())
            styles.emplace(one.text(), static_cast<int>(styles.size()));
        const auto of_style = [&](const Value& one) { return styles.at(one.text()); };
        const auto of_tier = [](const Value& one) { return static_cast<int>(named<Tier>(one.text())); };
        style = By<BuildingKind, int>(table("streets", "scenery")["FENCES"], NONE, of_style);
        rarity = By<BuildingKind, int>(table("rarity", "RARITY"), NONE, of_tier);
        iron = styles.at("iron");
    }

    By<BuildingKind, int> style;   // NONE for what stands in no fence
    By<BuildingKind, int> rarity;  // NONE for what has none
    int iron = 0;                  // round engine sheds
};

const Rules& rules() {
    static const Rules found;
    return found;
}

}  // namespace

std::vector<Fence> fences_of(const Constructions& built, const Land& land, const Rails& rails, Cell cell, double viewer) {
    std::vector<Fence> found;
    const std::vector<Construction>& standing = built.at(cell);
    if (standing.empty() || built.station_at(cell) != nullptr) return found;
    const Grid& grid = land.grid();
    const auto by_land = [&](int side) {
        const Cell beyond = grid.track_exit(cell, 2 * side).cell;
        return grid.contains(beyond) && land.terrain_at(beyond) == Terrain::LAND;
    };
    // The sides track leaves the cell across, which stay open.
    int crossed = 0;
    for (const Track& piece : built.track_at(cell))
        for (const int point : piece.ends)
            if (point % 2 == 0) crossed |= 1 << point / 2;
    const int flat = grid.flat(cell), corners = rails.corners_on_track(flat);
    // How near the viewer a side lies, and of two as near the one further to the left.
    const auto nearer = [&](int side) {
        const double turn = (60.0 * side - viewer) * std::numbers::pi / 180;
        return std::pair(std::round(std::cos(turn) * 1e6), std::round(std::sin(turn) * 1e6));
    };
    const std::vector<Taken> taken = laid_out(built, land, cell);
    for (std::size_t i = 0; i < standing.size(); ++i) {
        int style = NONE, rarity = NONE, open = crossed;
        if (std::holds_alternative<Annex>(standing[i])) {
            style = rules().iron;
            const int lead = lead_end(grid, built, cell);
            open |= 1 << lead / 2 | 1 << (lead + 1) / 2 % SIDES;
        } else if (const auto* building = std::get_if<Building>(&standing[i])) {
            style = rules().style[building->kind];
            rarity = rules().rarity[building->kind];
        }
        if (style == NONE) continue;
        std::vector<int> sides;
        for (const int side : taken[i].sixths)
            if ((open >> side & 1) == 0 && by_land(side)) sides.push_back(side);
        if (sides.empty()) continue;
        // No gate stands on a side track runs along, both its ends on it, if there is another.
        const auto off_track = [&](int side) { return (corners >> side & corners >> (side + 1) % SIDES & 1) == 0; };
        std::vector<int> may;
        std::ranges::copy_if(sides, std::back_inserter(may), off_track);
        const int gate = std::ranges::max(may.empty() ? sides : may, {}, nearer);
        for (const int side : sides)
            found.push_back({side, style, side == gate && rarity != NONE ? rarity + 1 : 0, rails.fence_on_track(flat, side)});
    }
    return found;
}

std::vector<Fence> fences_of_square(const Constructions& built, const Land& land, Cell cell, double viewer) {
    // For each place the thirds of sides it lies by, as side and third; the middle one lies by none.
    struct By {
        int side, third;
    };
    static const std::vector<By> RIM[9] = {{{2, 2}, {3, 0}}, {{3, 1}}, {{3, 2}, {0, 0}}, {{2, 1}}, {}, {{0, 1}}, {{1, 2}, {2, 0}}, {{1, 1}}, {{0, 2}, {1, 0}}};
    static constexpr Cell BESIDE[4] = {{0, 1}, {1, 0}, {0, -1}, {-1, 0}};
    std::vector<Fence> found;
    const std::vector<Construction>& standing = built.at(cell);
    if (standing.empty()) return found;
    const Grid& grid = land.grid();
    const auto by_land = [&](int side) {
        const Cell beyond = {cell.row + BESIDE[side].row, cell.col + BESIDE[side].col};
        return grid.contains(beyond) && land.terrain_at(beyond) == Terrain::LAND;
    };
    // How near the viewer it lies, as on hexagons, and of a side that is all of one building the middle.
    const auto nearer = [&](By one) {
        const double turn = (90.0 * one.side - viewer) * std::numbers::pi / 180;
        return std::tuple(std::round(std::cos(turn) * 1e6), std::round(std::sin(turn) * 1e6), one.third == 1);
    };
    const std::vector<Taken> taken = laid_out(built, land, cell);
    for (std::size_t i = 0; i < standing.size(); ++i) {
        const auto* building = std::get_if<Building>(&standing[i]);
        if (building == nullptr || rules().style[building->kind] == NONE) continue;
        const int style = rules().style[building->kind], rarity = rules().rarity[building->kind];
        std::vector<By> along;
        for (const int place : taken[i].sixths)
            for (const By one : RIM[place])
                if (by_land(one.side) && (built.under_rails(cell) >> place & 1) == 0) along.push_back(one);
        if (along.empty()) continue;
        const By gate = std::ranges::max(along, {}, nearer);
        for (const By one : along) {
            const bool gated = one.side == gate.side && one.third == gate.third && rarity != NONE;
            found.push_back({one.side + 4 * one.third, style, gated ? rarity + 1 : 0, 0});
        }
    }
    return found;
}

}  // namespace rail::streets
