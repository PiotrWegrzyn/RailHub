#include "room.hpp"

#include <algorithm>
#include <cmath>

#include "../growth/lines.hpp"
#include "../tables.hpp"
#include "../trade/points.hpp"
#include "clearing.hpp"

namespace rail {

namespace {

// Whether the line lets one more of its first kind go up in a cell (Growth.ladder_allows).
bool allows(const Line& line, const Constructions& built, const Grid& grid, Cell cell) {
    static const int nearby = static_cast<int>(table("growth", "NEIGHBOURHOOD_STEPS").integer());
    const BuildingKind first = line.first();
    const auto on_line = [&](BuildingKind kind) { return line.has(kind); };
    const auto sum = [&](int steps, const auto& each) {
        int found = 0;
        for (const Near& near : grid.within(cell, steps))
            for (const Construction& one : built.at(near.cell))
                if (const auto* building = std::get_if<Building>(&one)) found += each(building->kind);
        return found;
    };
    const auto is_first = [&](BuildingKind kind) { return static_cast<int>(kind == first); };
    if (line.most_per_cell) {
        const int held = line.one_per_cell ? sum(0, [&](BuildingKind kind) { return static_cast<int>(on_line(kind)); })
                                           : sum(0, is_first);
        if (held >= *line.most_per_cell) return false;
    }
    if (line.crowded_at && sum(nearby, people_in) >= *line.crowded_at) return false;
    if (line.most_nearby && sum(nearby, is_first) >= *line.most_nearby) return false;
    return !line.apart || sum(*line.apart, [&](BuildingKind kind) { return static_cast<int>(on_line(kind)); }) == 0;
}

}  // namespace

std::set<Cell> Room::move_aside(Cell cell, int units, const std::set<Cell>& keep_clear, const std::set<int>* points,
                                const unsigned* under) {
    Dice dice(cell);
    std::set<Cell> changed;
    for (const Building& one : blocked_by_track(built_, cell, points, under)) changed.merge(move(one, dice, keep_clear));
    while (built_.space_left(cell) < units) {
        const Buildings here = leaving_order(built_.buildings_at(cell));
        if (here.empty()) break;
        changed.merge(move(here.front(), dice, keep_clear));
    }
    return changed;
}

std::set<Cell> Room::move(const Building& building, Dice& dice, const std::set<Cell>& keep_clear) {
    static const int steps = static_cast<int>(table("room", "SPILL_STEPS").integer());
    const auto [cell, kind] = building;
    const int owned = shares_.lose(cell, kind, 1);
    built_.remove(building);
    const Line* line = line_of(kind);
    if (line == nullptr) return {cell};
    struct Choice {
        Near near;
        double land, luck;
    };
    std::vector<Choice> choices;
    for (const Near& near : land_.grid().within(cell, steps)) {
        const double land = weigh(line->land(), land_, near.cell);
        choices.push_back({near, land, std::pow(dice.next(), 1.0 / std::max(land, 1e-12))});
    }
    std::stable_sort(choices.begin(), choices.end(), [](const Choice& a, const Choice& b) {
        return a.near.away != b.near.away ? a.near.away < b.near.away : a.luck > b.luck;
    });
    for (const auto& [near, land, luck] : choices) {
        const Building moved = {near.cell, kind};
        if (near.cell == cell || land <= 0 || keep_clear.contains(near.cell) || built_.why_not(moved)) continue;
        if (kind == line->kinds.front() && !allows(*line, built_, land_.grid(), near.cell)) continue;
        built_.build(moved);
        if (owned > 0) shares_.own(near.cell, kind, owned);
        return {cell, near.cell};
    }
    return {cell};
}

}  // namespace rail
