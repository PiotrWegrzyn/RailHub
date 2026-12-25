#include "town.hpp"

#include <algorithm>

#include "../building/spots.hpp"
#include "../money/by.hpp"
#include "../tables.hpp"
#include "noise.hpp"
#include "print.hpp"

namespace rail::streets {

namespace {

struct Rules {
    Rules() : grown(false), own_ground(false) {
        const Value& read = table("streets", "town_fillers");
        const auto number = [&](const char* name) { return static_cast<int>(read[name].integer()); };
        dense = number("DENSE_NEIGHBOURHOOD");
        park = number("PARK_FROM");
        square = number("SQUARE_FROM");
        market = number("MARKET_FROM");
        vegetables = read["VEGETABLE_SHARE"].real();
        seed = number("VEGETABLE_SEED");
        people = By<BuildingKind, int>(read["PEOPLE"], 0, [](const Value& one) { return static_cast<int>(one.integer()); });
        const Value& from_land = table("streets", "ground_palette")["GROWN_FROM_LAND"];
        for (const BuildingKind kind : names_in<BuildingKind>(from_land)) grown[kind] = true;
        for (const BuildingKind kind : names_in<BuildingKind>(read["OWN_GROUND"])) own_ground[kind] = true;
    }

    int dense;                 // how many of a cell and the six round it have to be a town's for more than gardens
    int park, square, market;  // from how many people round a cell it has each
    double vegetables;         // the share of cells with gardens that grow vegetables, picked with this seed
    int seed;
    By<BuildingKind, int> people;       // how many live or work in each
    By<BuildingKind, bool> grown;       // from the land: no town of it
    By<BuildingKind, bool> own_ground;  // stands on neither lawn nor setts
};

const Rules& rules() {
    static const Rules found;
    return found;
}

std::uint8_t bits(const std::vector<int>& sixths) {
    int found = 0;
    for (const int side : sixths) found |= 1 << side;
    return static_cast<std::uint8_t>(found);
}

// The ground a kind of plot lays under the buildings and the track of its cell: gardens none but the land's own.
Filler ground_under(Filler level) {
    if (level == Filler::SQUARE || level == Filler::MARKET) return Filler::SETTS;
    return level == Filler::PARK ? Filler::LAWN : Filler::NONE;
}

}  // namespace

Standings standings_of(const Constructions& built, const Land& land, Cell cell) {
    Standings found;
    const std::vector<Construction>& standing = built.at(cell);
    if (standing.empty()) return found;
    Print contents;
    for (const Construction& one : standing) {
        contents.add(one.index());
        if (const auto* building = std::get_if<Building>(&one)) {
            found.people += rules().people[building->kind];
            found.used += built.space_of(building->kind);
            found.built = found.built || !rules().grown[building->kind];
            contents.add(building->kind);
        } else if (const auto* track = std::get_if<Track>(&one)) {
            found.used += static_cast<int>(track->width);
            found.railway = true;
            for (const int point : track->ends) contents.add(point);
        } else if (std::holds_alternative<Annex>(one)) {
            found.used += built.room_needed(one);
            found.annex = true;
        } else {
            found.used += built.cell_space();
            found.railway = true;
        }
    }
    found.contents = contents.number();
    if (!found.roaded()) return found;
    const std::vector<Taken> taken = laid_out(built, land, cell);
    for (std::size_t i = 0; i < standing.size(); ++i) {
        const std::uint8_t sixths = bits(taken[i].sixths);
        found.taken |= sixths;
        const auto* building = std::get_if<Building>(&standing[i]);
        if (building != nullptr && rules().own_ground[building->kind]) continue;
        if (building != nullptr || std::holds_alternative<Annex>(standing[i])) found.on_ground |= sixths;
    }
    return found;
}

Town::Town(const Hexes& hexes) : hexes_(hexes) {}

// Counts something in a cell and in each round it.
void Town::spread(std::vector<int>& into, int cell, int amount) const {
    if (amount == 0) return;
    into[static_cast<std::size_t>(cell)] += amount;
    for (int side = 0; side < SIDES; ++side)
        if (const int other = hexes_.beside(cell, side); other != NONE) into[static_cast<std::size_t>(other)] += amount;
}

void Town::fill(const std::vector<Standings>& standing, const std::vector<int>& cells, const std::vector<std::uint8_t>& stream) {
    const auto count = static_cast<std::size_t>(hexes_.cells());
    crowd_.assign(count, 0);
    built_.assign(count, 0);
    sixths_.assign(count, {});
    const auto at = [&](int cell) -> const Standings& { return standing[static_cast<std::size_t>(cell)]; };
    for (const int cell : cells) {
        spread(crowd_, cell, at(cell).people);
        spread(built_, cell, at(cell).built ? 1 : 0);
    }
    const auto dense = [&](int cell) { return built_[static_cast<std::size_t>(cell)] >= rules().dense; };
    const auto market_fits = [&](int cell) {
        const Standings& here = at(cell);
        return here.built && dense(cell) && !here.railway && crowd(cell) >= rules().market && here.used < SIXTHS;
    };
    // A market goes to a cell with room for it busier than every one beside it with room for one, the first of those as busy.
    const auto is_market = [&](int cell) {
        if (!market_fits(cell)) return false;
        for (int side = 0; side < SIDES; ++side) {
            const int other = hexes_.beside(cell, side);
            if (other == NONE || !market_fits(other)) continue;
            if (crowd(other) > crowd(cell) || (crowd(other) == crowd(cell) && other < cell)) return false;
        }
        return true;
    };
    for (const int cell : cells) {
        const Standings& here = at(cell);
        const bool annexed = here.annex && dense(cell);
        if (!here.built && !annexed) continue;
        Filler level = Filler::GARDEN;
        if (dense(cell) && crowd(cell) >= rules().park) level = crowd(cell) >= rules().square ? Filler::SQUARE : Filler::PARK;
        if (!annexed && is_market(cell)) level = Filler::MARKET;

        const Filler ground = ground_under(level);
        Filler filler = level;
        if (here.railway && !here.annex) {
            filler = ground;
        } else if (level == Filler::GARDEN) {
            const auto [row, col] = hexes_.cell(cell);
            if (table_hash(row, col, rules().seed) < rules().vegetables) filler = Filler::VEGETABLES;
        }
        const bool garden = filler == Filler::GARDEN || filler == Filler::VEGETABLES;
        for (int side = 0; side < SIDES; ++side) {
            Filler& sixth = sixths_[static_cast<std::size_t>(cell)][static_cast<std::size_t>(side)];
            if ((here.taken >> side & 1) == 0)
                sixth = garden && (stream[static_cast<std::size_t>(cell)] >> side & 1) != 0 ? Filler::RIVERSIDE : filler;
            else if ((here.on_ground >> side & 1) != 0)
                sixth = ground;
        }
    }
}

}  // namespace rail::streets
