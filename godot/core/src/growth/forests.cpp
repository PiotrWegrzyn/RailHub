// Forests come and go with the people around them (railroads.sim.forests): people, industry and above all logging
// camps clear them, open grassland beside them grows over, and a camp left without forest moves on.
#include <algorithm>
#include <cmath>

#include "../tables.hpp"
#include "growth.hpp"

namespace rail {

namespace {

const Value& rules(const char* constant) { return table("forests", constant); }

// The chance of it happening at least once in so many months with this chance each month.
double over(double chance, int months) {
    return months == 1 ? chance : 1.0 - std::pow(1.0 - std::min(chance, 1.0), months);
}

}  // namespace

void Growth::change_forests(int months) {
    static const double BY_POINT = rules("FORESTS")["clearing_per_point"].real(), BY_CAMP = rules("FORESTS")["clearing_per_mill"].real();
    static const double SPREAD = rules("FORESTS")["spread_per_forest"].real(), PEOPLE = rules("POPULATION_PER_CLEARING_POINT").real();
    static const std::int64_t CAMPS_CLOSE_BELOW = rules("FORESTS")["mills_close_below"].integer();
    const auto grown_with = [&](int flat, Vegetation plants) {
        const auto at = static_cast<std::size_t>(flat);
        return land_.terrain[at] == static_cast<int>(Terrain::LAND) && land_.vegetation[at] == static_cast<int>(plants);
    };
    const auto sum_beside = [&](int flat, auto amount) {
        decltype(amount(flat)) sum = 0;
        for (int side = 0; side < census_.sides(); ++side)
            if (const int near = census_.beside(flat)[side]; near >= 0) sum += amount(near);
        return sum;
    };
    const auto forest = [&](int flat) { return static_cast<int>(grown_with(flat, Vegetation::FOREST)); };
    const auto camps = [&](int flat) { return odds_.served(Points::TIMBER, flat); };  // each by how satisfied it is

    std::vector<int> cleared, grown;
    for (int flat = 0; flat < grid().count(); ++flat) {
        if (!forest(flat)) continue;
        const double people = census_.nearby(Points::POPULATION, flat) / PEOPLE + census_.nearby(Points::INDUSTRY, flat);
        const double felling = camps(flat) + sum_beside(flat, camps);
        if (people <= 0 && felling <= 0) continue;
        if (luck_.next() < over(BY_POINT * people + BY_CAMP * felling, months)) cleared.push_back(flat);
    }
    for (int flat = 0; flat < grid().count(); ++flat) {
        if (!grown_with(flat, Vegetation::GRASS)) continue;
        const int forests = sum_beside(flat, forest);
        if (forests > 0 && luck_.next() < over(SPREAD * forests, months) && built_.at(grid().cell(flat)).empty()) grown.push_back(flat);
    }
    if (cleared.empty() && grown.empty()) return;
    for (const int flat : cleared) land_.plant(grid().cell(flat), Vegetation::GRASS);
    for (const int flat : grown) land_.plant(grid().cell(flat), Vegetation::FOREST);

    std::vector<Cell> closed;
    for (const int flat : census_.cells_with(BuildingKind::LOGGING_CAMP)) {
        if (forest(flat) + sum_beside(flat, forest) >= CAMPS_CLOSE_BELOW) continue;
        const Cell cell = grid().cell(flat);
        for (int left = census_.in(flat, BuildingKind::LOGGING_CAMP); left > 0; --left) {
            take_down({cell, BuildingKind::LOGGING_CAMP});
            closed.push_back(cell);
        }
    }
    cleared.insert(cleared.end(), grown.begin(), grown.end());
    odds_.forests_changed(cleared);
    for (const Cell cell : closed) next_camp(cell);
}

// Puts up a logging camp in place of a closed one, in any of the nearest cells one could go up in.
void Growth::next_camp(Cell closed) {
    static const int STEPS = static_cast<int>(rules("NEXT_CAMP_STEPS").integer());
    const Line& line = *line_of(BuildingKind::LOGGING_CAMP);
    std::vector<Cell> found;
    int steps = 0;
    for (const auto& [cell, away] : grid().within(closed, STEPS)) {
        if (away > steps && !found.empty()) break;
        steps = away;
        if (away > 0 && odds_.land(line, grid().flat(cell)) > 0 && fits(line, cell)) found.push_back(cell);
    }
    if (!found.empty()) build({found[luck_.below(static_cast<std::uint32_t>(found.size()))], BuildingKind::LOGGING_CAMP});
}

}  // namespace rail
