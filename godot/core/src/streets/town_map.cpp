#include "town_map.hpp"

#include <algorithm>

#include "../tables.hpp"
#include "../trains/sheds.hpp"
#include "print.hpp"

namespace rail::streets {

namespace {

// How many versions of what is built the changed cells are kept for.
constexpr std::size_t KEPT = 256;

struct Rules {
    int setts = static_cast<int>(table("streets", "road_surfaces")["SETTS_FROM"].integer());
    int streets = static_cast<int>(table("streets", "road_surfaces")["STREETS_FROM"].integer());
};

const Rules& rules() {
    static const Rules found;
    return found;
}

}  // namespace

TownMap::TownMap(const Constructions& built, const Land& land, const Stations& stations)
    : built_(built), land_(land), stations_(stations), hexes_(land.grid()), town_(hexes_), roads_(hexes_) {
    for (const std::uint8_t terrain : land.terrain) on_land_.push_back(static_cast<Terrain>(terrain) == Terrain::LAND);
}

void TownMap::follow(Age age) {
    const int version = built_.version();
    if (version == version_ && age == age_) return;
    const Grid& grid = land_.grid();
    const auto look_at = [&](Cell cell) {
        standing_[static_cast<std::size_t>(grid.flat(cell))] = standings_of(built_, land_, cell);
    };
    if (const auto changed = version_ == NONE ? std::nullopt : built_.changed_since(version_)) {
        for (const Cell cell : *changed) look_at(cell);
    } else {
        standing_.assign(static_cast<std::size_t>(grid.count()), {});
        for (const Cell cell : built_.cells()) look_at(cell);
    }
    cells_.clear();
    std::vector<int> roaded;
    for (int cell = 0; cell < hexes_.cells(); ++cell) {
        if (standing(cell).contents != 0) cells_.push_back(cell);
        if (standing(cell).roaded()) roaded.push_back(cell);
    }
    town_.fill(standing_, cells_, land_.stream);
    roads_.lay(on_land_, roaded);
    surfaces_.assign(static_cast<std::size_t>(hexes_.edges()), NO_ROAD);
    for (const int edge : roads_.all()) {
        const int busiest = std::max(town_.crowd(Hexes::first_of(edge)), town_.crowd(hexes_.second_of(edge)));
        surfaces_[static_cast<std::size_t>(edge)] = busiest >= rules().streets ? (age.motoring ? ASPHALT : STREET)
                                                    : busiest >= rules().setts ? SETTS
                                                                               : DIRT;
    }
    if (railway_version_ != built_.railway_version()) rails_.emplace(built_, land_);
    railway_version_ = built_.railway_version();
    crossings_.emplace(hexes_, grid, rails_->leaving(), surfaces_, age.age);
    houses_.clear();
    for (const Cell cell : built_.every_station_cell()) {
        Print look;
        for (const int point : built_.station_ends(cell)) look.add(point);
        look.add(width_through(built_, grid, cell));
        look.add(shown_level(built_, stations_, cell));
        houses_[grid.flat(cell)] = look.number();
    }

    std::vector<std::uint64_t> now = prints();
    if (version_ != NONE && age == age_) {
        Change change{version, {}};
        for (std::size_t cell = 0; cell < now.size(); ++cell)
            if (now[cell] != prints_[cell]) change.cells.push_back(static_cast<int>(cell));
        changes_.push_back(std::move(change));
        if (changes_.size() > KEPT) {
            known_from_ = changes_.front().version;
            changes_.pop_front();
        }
    } else {
        changes_.clear();
        known_from_ = version;
        turned_at_ = version == version_ ? version : NONE;
    }
    prints_ = std::move(now);
    version_ = version;
    age_ = age;
}

Road TownMap::road(int edge) const {
    const int cell = Hexes::first_of(edge), side = Hexes::side_of(edge);
    const Hexes::Key a = hexes_.key(hexes_.corner(cell, side)), b = hexes_.key(hexes_.corner(cell, side + 1));
    return {std::min(a, b), std::max(a, b), surface(edge), crossings_->closed(edge), std::nullopt};
}

std::optional<std::vector<int>> TownMap::changed_since(int version, std::optional<Age> seen) const {
    // A version still to come is of another game.
    if (version < known_from_ || version > version_) return std::nullopt;
    if (seen ? *seen != age_ : version == turned_at_) return std::nullopt;
    std::vector<int> found;
    for (const Change& change : changes_)
        if (change.version > version) found.insert(found.end(), change.cells.begin(), change.cells.end());
    std::ranges::sort(found);
    found.erase(std::ranges::unique(found).begin(), found.end());
    return found;
}

std::uint64_t TownMap::print(int cell) const {
    Print all;
    // What is kept clear of track and of the houses of stations goes by those of the cells it stands in.
    const auto add_railway = [&](int of) {
        all.add(rails_->print(of));
        const auto house = houses_.find(of);
        all.add(house == houses_.end() ? 0 : house->second);
    };
    all.add(standing(cell).contents);
    all.add(rails_->corners_on_track(cell));
    if (standing(cell).annex) all.add(lead_end(land_.grid(), built_, land_.grid().cell(cell)));
    add_railway(cell);
    for (int side = 0; side < SIDES; ++side) {
        const int edge = hexes_.edge(cell, side);
        all.add(surface(edge));
        all.add(surface(hexes_.away(cell, side)));
        all.add(sixths(cell)[static_cast<std::size_t>(side)]);
        // What goes along a road shows with the first of the cells beside it.
        if (side >= SIDES / 2 || surface(edge) == NO_ROAD) continue;
        add_railway(hexes_.second_of(edge));
        if (const Crossing* crossing = crossings_->at(edge)) {
            all.add(crossing->spread);
            all.add(crossing->way);
            all.add(crossing->along);
        }
    }
    for (const Planks& one : crossings_->planks(cell)) {
        for (const double part : {one.at.x, one.at.y, one.way, one.spread, one.reach}) all.add(part);
        all.add(one.made);
    }
    return all.number();
}

// The number of every cell with something of its own or of the streets, and nought for the rest.
std::vector<std::uint64_t> TownMap::prints() const {
    std::vector<std::uint64_t> found(standing_.size(), 0);
    const auto look_at = [&](int cell) {
        if (cell != NONE && found[static_cast<std::size_t>(cell)] == 0) found[static_cast<std::size_t>(cell)] = print(cell);
    };
    for (const int cell : cells_) look_at(cell);
    for (const int edge : roads_.all()) {
        const int cell = Hexes::first_of(edge), side = Hexes::side_of(edge);
        look_at(cell);
        look_at(hexes_.second_of(edge));
        // The road leads to the third cell at each of its corners too.
        look_at(hexes_.beside(cell, (side + SIDES - 1) % SIDES));
        look_at(hexes_.beside(cell, (side + 1) % SIDES));
    }
    return found;
}

}  // namespace rail::streets
