// What supply levels put up and close (railroads.sim.tiles.SUPPLY_ORDERS), and the few of each kind every map keeps.
#include <algorithm>

#include "../building/clearing.hpp"
#include "../money/boards.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/events.hpp"
#include "growth.hpp"

namespace rail {

namespace {

// What every level a supply tile goes up puts up: so many buildings drawn from its pool by the odds of each kind,
// or from a level on how many of them it closes instead.
struct Orders {
    int each = 0, closes_from = 0, closes = 0;
    std::vector<std::pair<BuildingKind, double>> odds;
    bool big = false;

    int closing(int level) const { return closes_from > 0 && level >= closes_from ? closes : 0; }
};

const Orders& orders_of(GoodsTile tile) {
    static const By<GoodsTile, Orders> ORDERS(table("tiles", "SUPPLY_ORDERS"), {}, [](const Value& read) {
        Orders found;
        found.each = static_cast<int>(read["each"].integer());
        if (const Value* from = read.find("closes_from")) found.closes_from = static_cast<int>(from->integer());
        found.closes = static_cast<int>(read["closes"].integer());
        for (const auto& [kind, odds] : read["odds"].dict()) found.odds.emplace_back(named<BuildingKind>(kind), odds.real());
        found.big = read["big"].truth();
        return found;
    });
    return ORDERS[tile];
}

bool is_plant(BuildingKind kind) { return table("goods", "PLANT_BURNS").find(name_of(kind)) != nullptr; }

std::optional<BuildingKind> big_of(BuildingKind kind) {
    const Value* sizes = table("constructions", "MERGED").find(name_of(kind));
    return sizes == nullptr ? std::nullopt : std::optional(named<BuildingKind>((*sizes)[0].text()));
}

int rule_of(const char* constant) { return static_cast<int>(table("growth", constant).integer()); }

}  // namespace

// Every level a supply tile went up since this last looked, one after another.
void Growth::order() {
    const Boards& boards = game_.module<Boards>();
    const int last = ordered_year_.value_or(year() - 1);
    ordered_year_ = year();
    for (int in = last + 1; in <= year(); ++in)
        for (const GoodsTile tile : all_of<GoodsTile>()) {
            const int before = boards.of_year(in - 1).supply[tile], after = boards.of_year(in).supply[tile];
            if (before == 0) continue;
            const Orders& orders = orders_of(tile);
            for (int level = before + 1; level <= after; ++level) {
                const int closing = orders.closing(level);
                if (closing > 0) close(tile, closing);
                else put_up(tile, orders.each, orders.big);
            }
        }
}

bool Growth::is_orderable(const Line& line) const {
    return !odds_.cells(line).empty() && !orders_ended(line.first(), year()) && is_open(line) && has_inputs(line);
}

std::vector<BuildingKind> Growth::orderable_of(GoodsTile tile) const {
    std::vector<BuildingKind> found;
    for (const auto& [kind, odds] : orders_of(tile).odds) {
        const Line* line = line_of(kind);
        if (is_plant(kind) ? is_plant_orderable(kind) : line != nullptr && line->first() == kind && is_orderable(*line)) found.push_back(kind);
    }
    return found;
}

By<BuildingKind, bool> Growth::orderable() const {
    follow();
    By<BuildingKind, bool> found(false);
    for (const GoodsTile tile : all_of<GoodsTile>())
        for (const BuildingKind kind : orderable_of(tile)) found[kind] = true;
    return found;
}

// First a kind of its pool that has opened since its last level, for sure, then the rest drawn by their odds; those
// that can't come up leave their odds to the others.
void Growth::put_up(GoodsTile tile, int many, bool big) {
    std::vector<BuildingKind> kinds = orderable_of(tile);
    if (ordering_.insert(tile).second) known_.insert(kinds.begin(), kinds.end());
    std::vector<BuildingKind> fresh;
    std::ranges::copy_if(kinds, std::back_inserter(fresh), [&](BuildingKind kind) { return !known_.contains(kind); });
    for (const BuildingKind kind : fresh) {
        if (many == 0) break;
        many -= ordered(kind, big);
    }
    while (many > 0 && !kinds.empty()) {
        std::vector<double> shares;
        double total = 0.0;
        for (const auto& [kind, odds] : orders_of(tile).odds)
            if (std::ranges::find(kinds, kind) != kinds.end()) {
                shares.push_back(odds);
                total += odds;
            }
        for (double& share : shares) share /= total;
        const auto at = kinds.begin() + luck_.one_of(shares);
        if (ordered(*at, big)) --many;
        else kinds.erase(at);
    }
}

// A building a supply level ordered goes up where it is likeliest, or with `big` its big works where one fits and
// else two of it; whether there was room for it.
bool Growth::ordered(BuildingKind kind, bool big) {
    if (is_plant(kind)) {
        const std::optional<Cell> site = site_of_plant(kind);
        if (!site) return false;
        known_.insert(kind);
        if (luck_.next() < rule.orders_share) build(Building{*site, kind});
        return true;
    }
    const Line& line = *line_of(kind);
    const std::optional<BuildingKind> grown = big ? big_of(kind) : std::nullopt;
    if (grown)
        if (const std::optional<Cell> cell = drawn(line, grown)) {
            put_ordered(line, *cell, *grown);
            return true;
        }
    bool put = false;
    for (int left = grown ? 2 : 1; left > 0; --left)
        if (const std::optional<Cell> cell = drawn(line)) {
            put_ordered(line, *cell, kind);
            put = true;
        }
    return put;
}

void Growth::put_ordered(const Line& line, Cell cell, BuildingKind kind) {
    known_.insert(line.first());
    if (luck_.next() >= rule.orders_share) return;
    build(Building{cell, kind});
    merge_after(cell, line, kind);
}

// Closes buildings of a tile's pool, picked at random.
void Growth::close(GoodsTile tile, int many) {
    for (; many > 0; --many) {
        std::vector<std::pair<BuildingKind, int>> standing;
        for (const auto& [kind, odds] : orders_of(tile).odds)
            for (const int flat : tally_.cells_with(kind)) standing.emplace_back(kind, flat);
        if (standing.empty()) return;
        const auto [kind, flat] = standing[luck_.below(static_cast<std::uint32_t>(standing.size()))];
        pull_down(grid().cell(flat), kind, 1);
    }
}

// A cell the line's next building, or one of another of its kinds, can go up in, drawn by how likely it is to come up
// there first, so that what is put up does not follow the buildings that breed; for a key building where none is
// likely, any cell it could stand on.
std::optional<Cell> Growth::drawn(const Line& line, std::optional<BuildingKind> kind) {
    static const std::size_t DRAWN = static_cast<std::size_t>(rule_of("DRAWN_TRIED")), ANYWHERE = static_cast<std::size_t>(rule_of("ANYWHERE_TRIED"));
    std::vector<int> cells;
    std::vector<double> weights;
    double total = 0.0;
    for (const int flat : odds_.cells(line)) {
        if (odds_.chance(line, flat) <= 0 || !meets_needs(line, flat)) continue;
        cells.push_back(flat);
        weights.push_back(odds_.coming_up(line, flat));
        total += weights.back();
    }
    if (total == 0.0)
        for (std::size_t i = 0; i < cells.size(); ++i) total += weights[i] = odds_.chance(line, cells[i]);
    std::vector<double> chances;
    std::vector<int> likely;
    for (std::size_t i = 0; i < cells.size(); ++i)
        if (weights[i] > 0) {
            likely.push_back(cells[i]);
            chances.push_back(weights[i] / total);
        }
    if (!likely.empty())
        for (const int at : luck_.some_of(chances, static_cast<int>(std::min(DRAWN, likely.size()))))
            if (const Cell cell = grid().cell(likely[static_cast<std::size_t>(at)]); fits(line, cell, kind)) return cell;
    if (!is_key(line.first())) return std::nullopt;
    std::vector<int> anywhere = odds_.cells(line);
    if (anywhere.empty())
        for (int flat = 0; flat < grid().count(); ++flat)
            if (!land_.is_locked(grid().cell(flat))) anywhere.push_back(flat);
    for (const int at : luck_.some_of(static_cast<int>(anywhere.size()), static_cast<int>(std::min(ANYWHERE, anywhere.size()))))
        if (const Cell cell = grid().cell(anywhere[static_cast<std::size_t>(at)]); land_.terrain_at(cell) == Terrain::LAND && fits(line, cell, kind))
            return cell;
    return std::nullopt;
}

int Growth::least_of(const Line& line) const {
    static const double LEAST = table("growth", "KEY_LEAST").real(), LAND = table("tilemap", "REFERENCE_LAND").real();
    if (is_key(line.first())) return std::max(1, static_cast<int>(whole(LEAST * land_cells_ / LAND)));
    const bool opens_later = line.from_year > 0 || kind_era(line.first()) > 1 ||
                             table("tiles", "KIND_OPENED_BY").find(name_of(line.first())) != nullptr;
    return opens_later && !is_one_off(line.first()) ? 1 : 0;
}

// One more of the first kind of every line that has opened and stands below its least.
void Growth::top_up() {
    for (const Line& line : lines()) {
        if (!is_open(line) || (rule.top_ups && !rule.top_ups->contains(line.first()))) continue;
        if (as_many_as_first(line) >= least_of(line) || !has_inputs(line)) continue;
        const std::optional<Cell> cell = drawn(line);
        if (!cell) continue;
        build(Building{*cell, line.first()});
        merge_after(*cell, line, line.first());
    }
}

}  // namespace rail
