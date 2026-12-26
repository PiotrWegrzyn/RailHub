#include "clearing.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <map>

#include "../money/prices.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

const char* const FROM = "demolition";

struct Kind {
    std::optional<double> price;
    bool one_off = false;
    bool half = false;
    int points = 0;
    std::string name;
};

const Kind& of(BuildingKind kind) {
    static const auto all = [] {
        std::vector<Kind> found;
        for (const BuildingKind one : all_of<BuildingKind>()) {
            Kind each;
            each.name = name_of(one);
            each.half = takes_half(one);
            for (const Value& name : table(FROM, "UNIQUE").list()) each.one_off |= name.text() == each.name;
            if (const Value* points = table("ladders", "POINTS").find(each.name)) {
                each.points = static_cast<int>((*points)[1].integer());
                if (!each.one_off)
                    each.price = table(FROM, "DEMOLITION_PER_POINT")[(*points)[0].text()].real() * each.points;
            }
            if (one == BuildingKind::SKYSCRAPER) each.price = table(FROM, "SKYSCRAPER_DEMOLITION").real();
            found.push_back(std::move(each));
        }
        return found;
    }();
    return all[static_cast<std::size_t>(kind)];
}

double number(const char* from, const char* constant) { return table(from, constant).real(); }

}  // namespace

std::optional<double> demolition_price(BuildingKind kind) { return of(kind).price; }

bool is_one_off(BuildingKind kind) { return of(kind).one_off; }

double surcharge(int anger) {
    static const double each = number("anger", "ANGER_SURCHARGE");
    return 1.0 + each * anger;
}

int cooled(int anger) { return anger - static_cast<int>(std::ceil(std::log2(1 + anger))); }

int cooling_year(int year) {
    static const int every = static_cast<int>(table("anger", "COOLING_YEARS").integer());
    return (year + every - 1) / every * every;
}

Buildings leaving_order(Buildings buildings) {
    std::stable_sort(buildings.begin(), buildings.end(), [](const Building& a, const Building& b) {
        const Kind &one = of(a.kind), &other = of(b.kind);
        return one.points != other.points ? one.points < other.points : one.name < other.name;
    });
    return buildings;
}

Buildings blocked_by_track(const Constructions& built, Cell cell, const std::set<int>* points, const unsigned* under) {
    if (under != nullptr) {
        if (!clear_rows(built.land().grid(), *under).empty()) return {};
    } else if (points == nullptr || !built.clear_halves(*points).empty()) {
        return {};
    }
    Buildings found = leaving_order(built.buildings_at(cell));
    std::erase_if(found, [](const Building& one) { return !of(one.kind).half; });
    return found;
}

std::optional<Buildings> clearing(const Constructions& built, Cell cell, int units, const std::set<int>* points,
                                  const unsigned* under) {
    int room = built.space_left(cell);
    if (room >= units && points == nullptr && under == nullptr) return Buildings();
    Buildings leaving = blocked_by_track(built, cell, points, under);
    const std::size_t blocked = leaving.size();
    for (const Building& one : leaving) {
        if (is_one_off(one.kind)) return std::nullopt;
        room += built.space_of(one.kind);
    }
    for (const Building& one : leaving_order(built.buildings_at(cell))) {
        if (blocked > 0 && of(one.kind).half) continue;
        if (room >= units) break;
        if (is_one_off(one.kind)) return std::nullopt;
        leaving.push_back(one);
        room += built.space_of(one.kind);
    }
    return leaving;
}

std::optional<Buildings> station_site(const Constructions& built, Cell cell) {
    if (built.space_left(cell) + built.track_room(cell) >= built.cell_space()) return Buildings();
    Buildings here = built.buildings_at(cell);
    if (std::any_of(here.begin(), here.end(), [](const Building& one) { return is_one_off(one.kind); }))
        return std::nullopt;
    return here;
}

Buildings strangers(const Buildings& leaving, const Shares& shares) {
    std::map<std::pair<Cell, BuildingKind>, int> others;
    Buildings found;
    for (const Building& one : leaving) {
        const auto [left, fresh] = others.try_emplace({one.cell, one.kind});
        if (fresh)
            left->second = shares.count(one.cell, one.kind) - shares.of(one.cell, one.kind) / Shares::in_one();
        if (left->second-- > 0) found.push_back(one);
    }
    return found;
}

double leaving_price(const Buildings& leaving, int anger, const Shares& shares) {
    const auto sum = [](const Buildings& all) {
        double found = 0.0;
        for (const Building& one : all) found += demolition_price(one.kind).value_or(0.0);
        return found;
    };
    return sum(leaving) + sum(strangers(leaving, shares)) * (surcharge(anger) - 1.0);
}

std::vector<Construction> bulldozed(const Constructions& built, Cell cell, BulldozeFilter only) {
    std::vector<Construction> found;
    for (const Construction& one : built.at(cell)) {
        const auto* building = std::get_if<Building>(&one);
        const bool taken = only == BulldozeFilter::TRACKS ? std::holds_alternative<Track>(one)
                                                          : building == nullptr || !is_one_off(building->kind);
        if (taken) found.push_back(one);
    }
    return found;
}

std::optional<double> bulldoze_price(const Constructions& built, const Land& land, Cell cell, int anger,
                                     const Shares& shares, BulldozeFilter only) {
    const std::vector<Construction> taken = bulldozed(built, cell, only);
    if (taken.empty()) return std::nullopt;
    Buildings buildings;
    for (const Construction& one : taken)
        if (const auto* building = std::get_if<Building>(&one)) buildings.push_back(*building);
    double total = number(FROM, "BULLDOZE_FACTOR") * leaving_price(buildings, anger, shares);
    for (const Construction& one : taken) {
        if (std::holds_alternative<Station>(one))
            total += number(FROM, "STATION_REMOVAL");
        else if (std::holds_alternative<Annex>(one))
            total += number(FROM, "FACILITY_REMOVAL");
        else if (const auto* track = std::get_if<Track>(&one))
            total += track_price(*track, land.ground(cell), land.grid().fine()) * number(FROM, "TRACK_REMOVAL_SHARE");
    }
    return total;
}

std::set<Cell> remove_added(Constructions& built, Cell station) {
    std::set<Cell> cells;
    for (const Cell cell : built.platforms(station)) {
        cells.insert(cell);
        if (const Station* platform = built.station_at(cell)) built.remove(Station(*platform));
    }
    for (const auto& [facility, cell] : built.annexes(station))
        if (const Annex* annex = built.annex_at(cell)) {
            built.remove(Annex(*annex));
            cells.insert(cell);
        }
    return cells;
}

std::set<Cell> remove_dead_branches(Constructions& built, const Grid& grid, Cell cell) {
    std::set<Cell> taken;
    for (int point = 0; point < grid.track_point_count(); ++point) {
        const auto [beside, entry] = grid.track_exit(cell, point);
        for (const Track& piece : built.track_at(beside)) {
            if (!piece.ends_at(entry)) continue;
            const int far = piece.other_end(entry);
            const std::vector<Track> others = built.track_at(beside);
            if (std::any_of(others.begin(), others.end(),
                            [&](const Track& one) { return one.ends_at(far) && one != piece; })) {
                built.remove(piece);
                taken.insert(beside);
            }
        }
    }
    return taken;
}

}  // namespace rail
