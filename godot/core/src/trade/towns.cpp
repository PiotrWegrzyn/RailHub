#include "towns.hpp"

#include <algorithm>
#include <cmath>
#include <set>

#include "../sums.hpp"
#include "../tables.hpp"
#include "amounts.hpp"
#include "points.hpp"

namespace rail {

void Towns::load(const Value& read) {
    places_.clear();
    version_ = built_.version();
    if (!read) return settle();
    next_ = static_cast<int>(read["next"].integer());
    for (const Value& one : read["cells"].list()) {
        const Cell cell = one[0].cell();
        if (const double sends = sent_from(cell); sends > EPSILON) places_[cell] = {static_cast<int>(one[1].integer()), sends};
    }
}

Value Towns::value() const {
    follow();
    List cells;
    for (const auto& [cell, place] : places_) cells.push_back(List{cell, place.town});
    return Dict{{"next", next_}, {"cells", std::move(cells)}};
}

int Towns::at(Cell cell) const {
    follow();
    const auto found = places_.find(cell);
    return found == places_.end() ? 0 : found->second.town;
}

int Towns::most_in(const std::vector<Near>& cells) const {
    follow();
    std::map<int, double> sent;
    for (const Near& near : cells)
        if (const auto found = places_.find(near.cell); found != places_.end())
            sent[found->second.town] += found->second.sends;
    int most = 0;
    for (const auto& [town, sends] : sent)
        if (most == 0 || sends > sent[most]) most = town;
    return most;
}

std::map<int, Towns::Town> Towns::all() const {
    follow();
    std::map<int, Town> found;
    for (const auto& [cell, place] : places_) {
        if (place.town == 0 || place.sends <= 0) continue;
        found[place.town].cells.push_back(cell);
        found[place.town].sends += place.sends;
    }
    return found;
}

double Towns::sent_from(Cell cell) const {
    return sum_of(built_.at(cell), [](const Construction& one) {
        const auto* building = std::get_if<Building>(&one);
        return building == nullptr ? 0.0 : passengers_of(building->kind);
    });
}

void Towns::follow() const {
    if (version_ == built_.version()) return;
    const auto changes = built_.changes_since(version_);
    version_ = built_.version();
    if (changes) {
        for (const auto& [version, cell, kind, count] : *changes)
            if (kind) add(cell, count * passengers_of(*kind));
        return;
    }
    std::set<Cell> all(built_.cells().begin(), built_.cells().end());
    for (const auto& [cell, place] : places_) all.insert(cell);
    std::vector<std::pair<double, Cell>> more;  // than before, what is gone first
    for (const Cell cell : all) {
        const auto held = places_.find(cell);
        more.emplace_back(sent_from(cell) - (held == places_.end() ? 0.0 : held->second.sends), cell);
    }
    std::ranges::sort(more);
    for (const auto& [passengers, cell] : more) add(cell, passengers);
}

void Towns::add(Cell cell, double passengers) const {
    if (std::abs(passengers) <= EPSILON) return;
    Place& place = places_[cell];
    place.sends += passengers;
    if (place.sends <= EPSILON) places_.erase(cell);
    else if (passengers > 0) paint_around(cell);
}

// Every place next to one that sends passengers takes the town sending the most of them there.
void Towns::paint_around(Cell cell) const {
    std::vector<Place*> around;
    std::map<int, double> votes;
    for (const Cell near : reached_from(cell)) {
        const auto found = places_.find(near);
        if (found == places_.end()) continue;
        around.push_back(&found->second);
        if (found->second.town != 0) votes[found->second.town] += found->second.sends;
    }
    int town = 0;
    for (const auto& [one, sent] : votes)
        if (town == 0 || sent > votes[town] + EPSILON) town = one;
    if (town == 0) town = next_++;
    for (Place* near : around) near->town = town;
    if (votes.size() > 1)
        for (auto& [at, place] : places_)
            if (votes.contains(place.town)) place.town = town;
}

std::vector<Cell> Towns::reached_from(Cell cell) const {
    static const int REACH = static_cast<int>(table("towns", "TOWN_REACH").integer());
    static const int SPAN = static_cast<int>(table("towns", "RIVER_SPAN").integer());
    const Grid& grid = land_.grid();
    std::set<Cell> reach, crossed;
    for (const Near& near : grid.within(cell, REACH)) {
        reach.insert(near.cell);
        if (land_.terrain_at(near.cell) == Terrain::RIVER) crossed.insert(near.cell);
    }
    std::set<Cell> edge = crossed;
    for (int width = 1; width < SPAN; ++width) {
        std::set<Cell> further;
        for (const Cell near : edge)
            for (const Cell far : grid.neighbours(near))
                if (land_.terrain_at(far) == Terrain::RIVER && !crossed.contains(far)) further.insert(far);
        crossed.insert(further.begin(), further.end());
        edge = std::move(further);
    }
    for (const Cell near : crossed)
        for (const Cell bank : grid.neighbours(near)) reach.insert(bank);
    return {reach.begin(), reach.end()};
}

void Towns::settle() {
    next_ = 1;
    std::vector<std::pair<double, Cell>> busiest;
    for (const Cell cell : built_.cells())
        if (const double sends = sent_from(cell); sends > 0) busiest.emplace_back(-sends, cell);
    std::ranges::sort(busiest);
    for (const auto& [sends, cell] : busiest) add(cell, -sends);
}

}  // namespace rail
