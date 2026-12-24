// Power plants (railroads.sim.power_plants): one more a year wherever those standing make less electricity than the
// homes and factories want, and those supply levels order, by big towns with none near and with their fuel made near.
#include <algorithm>

#include "../money/boards.hpp"
#include "../money/goods.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/points.hpp"
#include "growth.hpp"

namespace rail {

namespace {

const Value& rule(const char* constant) { return table("power_plants", constant); }
int number(const char* constant) { return static_cast<int>(rule(constant).integer()); }

struct Plant {
    BuildingKind kind{};
    double makes = 0.0;  // of electricity a month
    std::vector<std::pair<BuildingKind, double>> fuel;  // the buildings making its fuel, and how much of it a month
};

const std::vector<Plant>& all_plants() {
    static const auto PLANTS = [] {
        std::vector<Plant> found;
        for (const auto& [name, burns] : table("goods", "PLANT_BURNS").dict()) {
            Plant& plant = found.emplace_back();
            plant.kind = named<BuildingKind>(name);
            plant.makes = burns[2].real();
            for (const auto& [maker, points] : table("ladders", "POINTS").dict()) {
                const Value* makes = table("goods", "MAKES").find(maker);
                if (makes == nullptr) continue;
                for (const Good good : fits(named<Need>(burns[0].text())))
                    if (const Value* made = makes->find(name_of(good))) plant.fuel.emplace_back(named<BuildingKind>(maker), made->real());
            }
        }
        return found;
    }();
    return PLANTS;
}

const Plant& plant_of(BuildingKind kind) { return *std::ranges::find(all_plants(), kind, &Plant::kind); }

// What the map's homes and factories want of electricity a month in a year.
double electricity_wanted(const Census& census, int year) {
    static const double PER_POINT = rule("ELECTRICITY_PER_POINT").real();
    static const double FIRST = rule("ELECTRIFICATION")[0].real(), LAST = rule("ELECTRIFICATION")[1].real();
    double total = 0.0;
    for (const BuildingKind kind : all_of<BuildingKind>()) {
        const auto [points, value] = points_of(kind);
        if (points == Points::POPULATION || points == Points::INDUSTRY) total += static_cast<double>(census.standing(kind)) * value;
    }
    return PER_POINT * total * std::clamp((year - FIRST) / (LAST - FIRST), 0.0, 1.0);
}

// The cells with the most people around them, the most first, apart from each other and from these.
std::vector<Cell> biggest_towns(const Growth& growth, const std::vector<Cell>& away_from) {
    static const int APART = number("PLANT_APART");
    static const auto MOST = static_cast<std::size_t>(number("PLANT_TOWNS"));
    const Grid& grid = growth.grid();
    const Census& census = growth.census();
    std::vector<bool> taken(static_cast<std::size_t>(grid.count()));
    const auto take = [&](Cell cell) {
        for (const Near& near : grid.within(cell, APART)) taken[static_cast<std::size_t>(grid.flat(near.cell))] = true;
    };
    for (const Cell cell : away_from) take(cell);
    std::vector<std::pair<int, int>> places;  // people, and the cell, of which the last goes first where as many live
    for (int flat = 0; flat < grid.count(); ++flat)
        if (const int people = census.nearby(Points::POPULATION, flat); people > 0 && !taken[static_cast<std::size_t>(flat)])
            places.emplace_back(people, flat);
    std::ranges::sort(places, std::ranges::greater());
    std::vector<Cell> towns;
    for (const auto& [people, flat] : places) {
        if (towns.size() >= MOST) break;
        if (taken[static_cast<std::size_t>(flat)]) continue;
        towns.push_back(grid.cell(flat));
        take(towns.back());
    }
    return towns;
}

std::vector<Cell> towns_without_plant(const Growth& growth) {
    std::vector<Cell> standing;
    for (const Plant& plant : all_plants())
        for (const int flat : growth.census().cells_with(plant.kind)) standing.push_back(growth.grid().cell(flat));
    return biggest_towns(growth, standing);
}

// How much of a plant's fuel the buildings around a town make a month.
double fuel_near(const Growth& growth, Cell town, const Plant& plant) {
    static const int REACH = number("FUEL_REACH");
    const std::vector<Near> reach = growth.grid().within(town, REACH);
    const Census& census = growth.census();
    return sum_of(plant.fuel, [&](const auto& made) {
        int makers = 0;
        for (const Near& near : reach) makers += census.in(near.cell, made.first);
        return makers * made.second;
    });
}

std::optional<Cell> beside(const Growth& growth, Cell town, BuildingKind kind) {
    static const int STEPS = number("PLACE_STEPS");
    return growth.built().nearest_free(kind, town, STEPS);
}

// By whichever of these towns has the most of the plant's fuel made near it.
std::optional<Cell> site_among(const Growth& growth, const std::vector<Cell>& towns, BuildingKind kind) {
    if (towns.empty()) return std::nullopt;
    const Plant& plant = plant_of(kind);
    return beside(growth, *std::ranges::max_element(towns, {}, [&](Cell town) { return fuel_near(growth, town, plant); }), kind);
}

}  // namespace

// The first of each kind as soon as it opens. After it, by the town and of the kind with the most fuel around, or a
// coal one by the biggest town where none has any.
void Growth::build_power_plants() {
    follow();
    const Boards& boards = game_.module<Boards>();
    std::vector<const Plant*> open;
    for (const Plant& plant : all_plants())
        if (boards.era_come(kind_era(plant.kind), year())) open.push_back(&plant);
    if (open.empty()) return;
    std::vector<Cell> towns = towns_without_plant(*this);
    const auto missing = std::ranges::find_if(open, [&](const Plant* plant) { return census_.standing(plant->kind) == 0; });
    if (missing != open.end()) {
        if (towns.empty()) towns = biggest_towns(*this, {});
        const BuildingKind kind = (*missing)->kind;
        if (const auto cell = site_among(*this, towns, kind)) build({*cell, kind});
        return;
    }
    const double made = sum_of(all_plants(), [&](const Plant& plant) { return census_.standing(plant.kind) * plant.makes; });
    if (made >= electricity_wanted(census_, year()) || towns.empty()) return;
    Cell town = towns.front();
    BuildingKind kind = BuildingKind::POWER_PLANT;
    double most = 0.0;
    for (const Cell one : towns)
        for (const Plant* plant : open)
            if (const double fuel = fuel_near(*this, one, *plant); fuel > most) {
                most = fuel;
                town = one;
                kind = plant->kind;
            }
    if (const auto cell = beside(*this, town, kind)) build({*cell, kind});
}

// Once it has opened and something on the map makes its fuel.
bool Growth::is_plant_orderable(BuildingKind kind) const {
    if (!game_.module<Boards>().era_come(kind_era(kind), year())) return false;
    return std::ranges::any_of(plant_of(kind).fuel, [&](const auto& made) { return census().standing(made.first) > 0; });
}

std::optional<Cell> Growth::site_of_plant(BuildingKind kind) const { return site_among(*this, towns_without_plant(*this), kind); }

}  // namespace rail
