#include "lines.hpp"

#include <algorithm>
#include <cmath>
#include <string>

#include "../money/by.hpp"
#include "../tables.hpp"
#include "../trade/events.hpp"
#include "../trade/points.hpp"

namespace rail {

namespace {

template <class E, std::size_t N>
std::array<double, N> weights(const Value& read) {
    std::array<double, N> found;
    found.fill(1.0);
    for (const auto& [name, weight] : read.dict()) found[static_cast<std::size_t>(named<E>(name))] = weight.real();
    return found;
}

LandRules read_land(const Value& read) {
    LandRules found;
    found.vegetation = weights<Vegetation, count_of<Vegetation>>(read["vegetation"]);
    found.relief = weights<Relief, count_of<Relief>>(read["relief"]);
    found.temperature = weights<Temperature, count_of<Temperature>>(read["temperature"]);
    found.water = weights<Terrain, count_of<Terrain>>(read["water"]);
    // The sea is salty: unnamed, it does no more than dry land.
    if (!read["water"].dict().has(name_of(Terrain::SEA)))
        found.water[static_cast<std::size_t>(Terrain::SEA)] = found.water[static_cast<std::size_t>(Terrain::LAND)];
    found.minor_rivers = read["minor_rivers"].truth();
    found.forest_edge = read["forest_edge"].truth();
    found.forest_share = read["forest_share"].truth();
    found.beside_mountains = read["beside_mountains"].real();
    found.inland_plain = read["inland_plain"].real();
    found.least_forest_nearby = static_cast<int>(read["least_forest_nearby"].integer());
    if (const Value* most = read.find("most_latitude")) found.most_latitude = most->real();
    if (const Value* box = read.find("region"))
        found.region = {(*box)[0].real(), (*box)[1].real(), (*box)[2].real(), (*box)[3].real()};
    found.follows_forests = !read["vegetation"].dict().empty() || found.forest_edge || found.forest_share || found.least_forest_nearby > 0;
    return found;
}

// A number of people, or the level of a town that stands for one.
int people(const Value& read) {
    if (read.kind() == Value::Kind::INT) return static_cast<int>(read.integer());
    for (const Value& level : table("ladder_types", "TownLevel").list())
        if (level[1].text() == read.text()) return static_cast<int>(level[2].integer());
    throw Wrong("There is no town of " + read.text());
}

struct Read {
    std::vector<Line> lines;
    std::vector<LandRules> grounds;
};

const Read& all() {
    static const Read READ = [] {
        Read found;
        std::vector<std::string> lands;
        for (const Value& read : table("ladders", "LADDERS").list()) {
            Line line;
            line.number = static_cast<int>(found.lines.size());
            line.kinds = names_in<BuildingKind>(read["kinds"]);
            const std::string land = read["land"].json();
            const auto known = std::ranges::find(lands, land);
            line.ground = static_cast<int>(known - lands.begin());
            if (known == lands.end()) {
                lands.push_back(land);
                found.grounds.push_back(read_land(read["land"]));
            }
            line.base = read["base"].real();
            line.own_pull = read["own_pull"].real();
            for (const auto& [points, needed] : read["needs"].dict()) line.needs.emplace_back(named<Points>(points), people(needed));
            const auto next = [&](BuildingKind kind) { return *std::next(std::ranges::find(line.kinds, kind)); };
            for (const auto& [name, merge] : read["merges"].dict()) {
                const auto kind = named<BuildingKind>(name);
                const Value* into = merge.find("into");
                line.merges[kind] = {static_cast<int>(merge["needed"].integer()), static_cast<int>(merge["pulled_down"].integer()),
                                     into == nullptr ? next(kind) : named<BuildingKind>(into->text())};
            }
            for (const auto& [name, rise] : read["rises"].dict()) {
                const auto kind = named<BuildingKind>(name);
                line.rises[kind] = {next(kind), people(rise["people"]), rise["only_one"].truth()};
            }
            const auto maybe = [&](const char* key) -> std::optional<int> {
                const Value* held = read.find(key);
                return held == nullptr ? std::nullopt : std::optional(static_cast<int>(held->integer()));
            };
            line.most_per_cell = maybe("most_per_cell");
            line.most_nearby = maybe("most_nearby");
            line.apart = maybe("apart");
            line.crowded_at = maybe("crowded_at");
            line.land_cells_each = maybe("land_cells_each");
            line.starving_years = maybe("starving_years");
            line.one_per_cell = read["one_per_cell"].truth();
            line.skyscrapers = read["skyscrapers"].truth();
            line.from_year = static_cast<int>(read["from_year"].integer());
            found.lines.push_back(std::move(line));
        }
        return found;
    }();
    return READ;
}

// The first kinds of the lines that draw others apart from the rest of their kind of points.
const std::vector<BuildingKind>& drawing_lines() {
    static const auto FOUND = [] {
        std::vector<BuildingKind> found;
        for (const auto& [kind, draws] : table("breeding", "ALSO_DRAWN_BY").dict())
            for (const auto& [by, weight] : draws.dict())
                if (const auto line = find_named<BuildingKind>(by); line && !find_named<Points>(by) && std::ranges::find(found, *line) == found.end())
                    found.push_back(*line);
        return found;
    }();
    return FOUND;
}

int row_named(std::string_view name) {
    if (const auto points = find_named<Points>(name)) return static_cast<int>(*points);
    const auto& drawing = drawing_lines();
    return count_of<Points> + static_cast<int>(std::ranges::find(drawing, named<BuildingKind>(name)) - drawing.begin());
}

Breeding worked_out(const Line& line) {
    static const double UNIT = table("ladders", "CHANCE_UNIT").real(), FAR_SHARE = table("breeding", "FAR_SHARE").real();
    static const auto HEAVY = names_in<BuildingKind>(table("ladders", "HEAVY_INDUSTRY"));
    const auto [own, value] = points_of(line.first());
    const bool heavy = std::ranges::find(HEAVY, line.first()) != HEAVY.end();
    const std::string category = name_of(heavy ? Points::HEAVY : own);
    const auto put = [](Weights& into, int row, double weight) {
        for (auto& [held, each] : into)
            if (held == row) {
                each = weight;
                return;
            }
        into.emplace_back(row, weight);
    };
    Weights near;
    if (const Value* drawn = table("breeding", "DRAWN_BY").find(category))
        for (const auto& [name, weight] : drawn->dict()) put(near, row_named(name), weight.real());
    else
        put(near, static_cast<int>(own), 1.0);
    if (const Value* also = table("breeding", "ALSO_DRAWN_BY").find(name_of(line.first())))
        for (const auto& [name, weight] : also->dict()) put(near, row_named(name), weight.real());
    Weights far = near;
    for (auto& [row, weight] : far) weight *= FAR_SHARE;
    if (const Value* apart = table("breeding", "FAR").find(category))
        for (const auto& [name, weight] : apart->dict()) put(far, row_named(name), weight.real());
    Breeding found;
    const auto split = [](const Weights& all, Weights& drawn, Weights& shunned) {
        for (const auto& [row, weight] : all)
            if (weight > 0) drawn.emplace_back(row, weight);
            else if (weight < 0) shunned.emplace_back(row, -weight);
    };
    split(near, found.drawn_near, found.shunned_near);
    split(far, found.drawn_far, found.shunned_far);
    found.spawn = UNIT * line.base;
    found.pull = UNIT * line.own_pull;
    found.homes = own == Points::POPULATION;
    found.each_served = found.homes ? 1.0 : 1.0 / value;
    return found;
}

By<BuildingKind, bool> listed_in(const char* module, const char* constant) {
    By<BuildingKind, bool> found(false);
    for (const BuildingKind kind : names_in<BuildingKind>(table(module, constant))) found[kind] = true;
    return found;
}

}  // namespace

const std::vector<Line>& lines() { return all().lines; }
const std::vector<LandRules>& grounds() { return all().grounds; }
bool Line::has(BuildingKind kind) const { return std::ranges::find(kinds, kind) != kinds.end(); }
const LandRules& Line::land() const { return grounds()[static_cast<std::size_t>(ground)]; }

const Line* line_of(BuildingKind kind) {
    static const auto LINES = [] {
        By<BuildingKind, const Line*> found(nullptr);
        for (const Line& line : lines())
            for (const BuildingKind one : line.kinds)
                if (found[one] == nullptr) found[one] = &line;
        return found;
    }();
    return LINES[kind];
}

int point_rows() { return count_of<Points> + static_cast<int>(drawing_lines().size()); }

std::optional<int> row_of_line(BuildingKind kind) {
    static const auto ROWS = [] {
        By<BuildingKind, std::optional<int>> found;
        const auto& drawing = drawing_lines();
        for (std::size_t i = 0; i < drawing.size(); ++i)
            for (const BuildingKind one : line_of(drawing[i])->kinds) found[one] = count_of<Points> + static_cast<int>(i);
        return found;
    }();
    return ROWS[kind];
}

const Breeding& breeding_of(const Line& line) {
    static const auto BREEDINGS = [] {
        std::vector<Breeding> found;
        for (const Line& one : lines()) found.push_back(worked_out(one));
        return found;
    }();
    return BREEDINGS[static_cast<std::size_t>(line.number)];
}

bool is_undying(BuildingKind kind) {
    static const auto KINDS = listed_in("dying", "UNDYING");
    return KINDS[kind];
}

bool is_key(BuildingKind kind) {
    static const auto KINDS = listed_in("growth", "KEY_BUILDINGS");
    return KINDS[kind];
}

bool is_pit(BuildingKind kind) {
    static const auto KINDS = listed_in("breeding", "PITS");
    return KINDS[kind];
}

int dies_after(BuildingKind kind) {
    static const auto MONTHS = [] {
        By<BuildingKind, int> found(static_cast<int>(table("dying", "DIE_AFTER_MONTHS").integer()));
        for (const Line& line : lines())
            if (line.starving_years)
                for (const BuildingKind one : line.kinds) found[one] = *line.starving_years * 12;
        for (const BuildingKind kind : all_of<BuildingKind>())
            if (is_home(kind)) found[kind] = static_cast<int>(table("dying", "HOMES_DIE_AFTER_MONTHS").integer());
        return found;
    }();
    return MONTHS[kind];
}

double weigh(const LandRules& rules, const Land& land, Cell cell) {
    const Ground own = land.ground(cell);
    if (own.terrain != Terrain::LAND) return 0.0;
    const double ground = rules.vegetation[static_cast<std::size_t>(own.vegetation)] *
                          rules.relief[static_cast<std::size_t>(own.relief)] *
                          rules.temperature[static_cast<std::size_t>(own.temperature)];
    if (ground == 0.0) return 0.0;
    if (rules.most_latitude || rules.region) {
        const auto [lon, lat] = land.lonlat(cell);
        if (rules.most_latitude && std::abs(lat) >= *rules.most_latitude) return 0.0;
        if (rules.region) {
            const auto [west, east, south, north] = *rules.region;
            if (lon < west || lon > east || lat < south || lat > north) return 0.0;
        }
    }
    const auto water = [&](Terrain terrain) { return rules.water[static_cast<std::size_t>(terrain)]; };
    double best = 0.0;
    bool wet = false, mountains = false, open_flat = false, open_water = false;
    int forests = own.vegetation == Vegetation::FOREST;
    for (const Cell near : land.grid().neighbours(cell)) {
        const Ground beside = land.ground(near);
        mountains |= beside.relief == Relief::MOUNTAINS;
        if (beside.terrain != Terrain::LAND) {
            wet = true;
            best = std::max(best, water(beside.terrain));
            open_water |= beside.terrain == Terrain::SEA || beside.terrain == Terrain::LAKE;
        } else if (beside.vegetation == Vegetation::FOREST) {
            ++forests;
        } else if (beside.relief == Relief::FLAT) {
            open_flat = true;
        }
    }
    if (rules.minor_rivers && own.stream) {
        wet = true;
        best = std::max(best, water(Terrain::RIVER));
    }
    double weight = ground * (wet ? best : water(Terrain::LAND));
    if (mountains) weight *= rules.beside_mountains;
    if (rules.forest_edge && !open_flat) return 0.0;
    if (forests < rules.least_forest_nearby) return 0.0;
    if (rules.forest_share) weight = weight * forests / static_cast<double>(land.grid().edge_normals().size() + 1);
    if (own.relief == Relief::FLAT && !open_water) weight *= rules.inland_plain;
    return weight;
}

}  // namespace rail
