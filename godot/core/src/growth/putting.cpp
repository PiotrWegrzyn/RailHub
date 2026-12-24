// Buildings coming up, making room, merging into bigger ones, rising with the people around them, giving way to
// towns and dying out (railroads.sim.growth, room).
#include <algorithm>
#include <cmath>
#include <numeric>

#include "../building/building.hpp"
#include "../building/clearing.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/points.hpp"
#include "../trade/trade.hpp"
#include "growth.hpp"

namespace rail {

namespace {

int steps(const char* constant) { return static_cast<int>(table("growth", constant).integer()); }

int spill_steps() {
    static const int STEPS = static_cast<int>(table("room", "SPILL_STEPS").integer());
    return STEPS;
}

bool is_merged_works(BuildingKind kind) {
    static const By<BuildingKind, bool> GREW(table("constructions", "GREW_FROM"), false, [](const Value&) { return true; });
    return GREW[kind];
}

}  // namespace

int Growth::pull_down(Cell cell, BuildingKind kind, int many) {
    const int owned = game_.module<Works>().shares().lose(cell, kind, many);
    for (int i = 0; i < many; ++i) built_.remove(Building{cell, kind});
    follow();
    return owned;
}

// Only where fewer people live around than its line lets grow.
void Growth::crowd_out() {
    for (const Line& line : lines()) {
        if (!line.crowded_at) continue;
        for (const int flat : tally_.cells_with(line.first()))
            if (tally_.nearby(Points::POPULATION, flat) >= *line.crowded_at)
                pull_down(grid().cell(flat), line.first(), tally_.in(flat, line.first()));
    }
}

// Puts up the line's first kind on a turn in a cell, in it or close by, and merges up with its kind around it. A
// cell holding as many as it may takes no turn, but a clay or sand pit breeds into the cells beside its own.
void Growth::turn(const Line& line, Cell cell) {
    if (line.land_cells_each && as_many_as_first(line) >= land_cells_ / *line.land_cells_each) return;
    if (!(is_pit(line.first()) ? allows_around(line, cell) : allows(line, cell)) || !has_inputs(line)) return;
    Cell at;
    if (put_near(cell, line, 1, false, at) || put_near(cell, line, spill_steps(), true, at)) merge_after(at, line, line.first());
}

// Puts up the line's first kind in a cell up to so many steps away that will take it, picked at random by how well
// the land suits it, or with `nearest_first` among those as near and never in the cell itself.
bool Growth::put_near(Cell cell, const Line& line, int most, bool nearest_first, Cell& at) {
    struct Choice {
        Near near;
        double land, luck;
    };
    std::vector<Choice> choices;
    for (const Near& near : grid().within(cell, most)) {
        const double land = odds_.land(line, grid().flat(near.cell));
        choices.push_back({near, land, std::pow(luck_.next(), 1.0 / std::max(land, 1e-12))});
    }
    std::ranges::stable_sort(choices, [&](const Choice& one, const Choice& other) {
        return nearest_first && one.near.away != other.near.away ? one.near.away < other.near.away : one.luck > other.luck;
    });
    for (const auto& [near, land, luck] : choices) {
        const Building one = {near.cell, line.first()};
        if ((nearest_first && near.cell == cell) || land <= 0 || built_.why_not(one) || !allows(line, near.cell)) continue;
        build(one);
        at = near.cell;
        return true;
    }
    return false;
}

// Once a building has come up, however it came up: if enough of its kind now stand around it, they make the next
// size up, and so on up from where that went up while each next size has enough.
void Growth::merge_after(Cell cell, const Line& line, BuildingKind kind) {
    const Line* on = &line;
    while (merge_step(cell, on, kind)) {
    }
}

bool Growth::merge_step(Cell& cell, const Line*& line, BuildingKind& kind) {
    static const int NEAR = steps("NEIGHBOURHOOD_STEPS"), MERGE = steps("MERGE_STEPS"), FLATS = steps("SKYSCRAPER_FLATS");
    const std::vector<Cell> near = cells_within(cell, NEAR);
    if (kind == BuildingKind::FLATS && line->skyscrapers) {
        if (around(kind, near) < FLATS || !gather_into(cell, line->kinds, BuildingKind::SKYSCRAPER)) return false;
        kind = BuildingKind::SKYSCRAPER;
        return true;
    }
    const auto merge = line->merges.find(kind);
    if (merge == line->merges.end()) return false;
    const auto [needed, pulled_down, big] = merge->second;
    const Line* into = line->has(big) ? line : line_of(big);
    if (into == nullptr) return false;
    const bool home = people_in(big) > 0;
    const std::vector<Cell> area = home ? near : cells_within(cell, MERGE);
    if (around(kind, area) < needed) return false;
    if (into->one_per_cell) {
        int held = 0;
        for (const BuildingKind one : into->kinds) held += tally_.in(cell, one);
        if (into->has(kind)) held -= std::min(tally_.in(cell, kind), pulled_down);
        if (held > 0) return false;
    }
    if (home) {
        const std::vector<BuildingKind> smaller(line->kinds.begin(), std::ranges::find(line->kinds, big));
        if (!gather_into(cell, smaller, big)) return false;
        line = into;
        kind = big;
        return true;
    }
    std::vector<Cell> sites;
    for (const Cell one : area)
        if (tally_.in(one, kind) > 0) sites.push_back(one);
    for (const Cell site : best_suited(*into, std::move(sites))) {
        std::vector<Cell> from = {site};
        std::ranges::copy_if(area, std::back_inserter(from), [&](Cell one) { return one != site; });
        if (!replace(site, from, kind, pulled_down, big)) continue;
        cell = site;
        line = into;
        kind = big;
        return true;
    }
    return false;
}

// The cell where a line's buildings are likeliest to come up first goes first: by the land, what draws them and what
// keeps them away, never by how its own breed.
std::vector<Cell> Growth::best_suited(const Line& line, std::vector<Cell> cells) const {
    std::vector<std::pair<double, Cell>> found;
    for (const Cell cell : cells) found.emplace_back(-odds_.coming_up(line, grid().flat(cell)), cell);
    std::ranges::stable_sort(found, {}, &std::pair<double, Cell>::first);
    for (std::size_t i = 0; i < cells.size(); ++i) cells[i] = found[i].second;
    return cells;
}

int Growth::around(BuildingKind kind, const std::vector<Cell>& cells) const {
    return std::accumulate(cells.begin(), cells.end(), 0, [&](int sum, Cell one) { return sum + tally_.in(one, kind); });
}

std::vector<Cell> Growth::cells_within(Cell cell, int steps) const {
    std::vector<Cell> found;
    for (const Near& near : grid().within(cell, steps)) found.push_back(near.cell);
    return found;
}

// Puts up a home, pulling down as many people as it houses from these homes nearby: the first of them first, each
// from the nearest cells first.
bool Growth::gather_into(Cell cell, const std::vector<BuildingKind>& homes, BuildingKind into) {
    static const int GATHER = steps("GATHER_STEPS");
    int wanted = people_in(into);
    const std::vector<Cell> near = cells_within(cell, GATHER);
    std::vector<Taken> plan;
    for (const BuildingKind kind : homes) {
        const int each = people_in(kind);
        for (const Cell one : near) {
            if (wanted <= 0) break;
            const int take = std::min(tally_.in(one, kind), (wanted + each - 1) / each);
            if (take == 0) continue;
            plan.push_back({one, kind, take});
            wanted -= take * each;
        }
    }
    return wanted <= 0 && put_in(cell, plan, into);
}

// Pulls down so many of a kind in the area, the cell's own first and then from the fullest cells, and puts up a
// building of another in the cell.
bool Growth::replace(Cell cell, const std::vector<Cell>& area, BuildingKind kind, int wanted, BuildingKind into) {
    if (built_.site_problem(Building{cell, into}) || around(kind, area) < wanted) return false;
    std::vector<Cell> from = area;
    std::stable_sort(from.begin() + 1, from.end(), [&](Cell one, Cell other) { return tally_.in(one, kind) > tally_.in(other, kind); });
    std::vector<Taken> plan;
    for (const Cell one : from) {
        const int take = std::min(wanted, tally_.in(one, kind));
        if (take > 0) plan.push_back({one, kind, take});
        wanted -= take;
        if (wanted == 0) break;
    }
    return put_in(cell, plan, into);
}

// A big or mega works pulls the cell's other buildings down if it must, and a port, which fills its cell, moves them
// aside. A merged port keeps the player's biggest stake in any of the ports it merged; other buildings share out what
// the player held of all they pulled down.
bool Growth::put_in(Cell cell, const std::vector<Taken>& plan, BuildingKind into) {
    const Building one = {cell, into};
    if (built_.site_problem(one)) return false;
    int freed = 0;
    if (is_merged_works(into) || is_port(into)) {
        for (const Building& here : built_.buildings_at(cell)) freed += rules_of(here.kind).space;
    } else {
        for (const auto& [near, kind, many] : plan)
            if (near == cell) freed += many * rules_of(kind).space;
    }
    const int space = rules_of(into).space;
    if (space > built_.space_left(cell) + freed) return false;
    Ports& ports = game_.module<Trade>().ports();
    std::vector<std::pair<Cell, Port>> merging;
    for (const Taken& taken : plan)
        if (is_port(taken.kind))
            if (auto port = ports.take(taken.cell)) merging.emplace_back(taken.cell, std::move(*port));
    int owned = 0, taken_down = 0;
    double biggest = 0.0;
    for (const auto& [near, kind, many] : plan) {
        const int shares = pull_down(near, kind, many);
        owned += shares;
        taken_down += many;
        biggest = std::max(biggest, static_cast<double>(shares) / many);
    }
    if (is_port(into)) {
        room_.move_aside(cell, space);
        follow();
    } else {
        clear(cell, space);
    }
    build(one);
    if (is_port(into) && !merging.empty()) ports.merge(cell, into, merging);
    const double stake = is_port(into) ? biggest : static_cast<double>(owned) / std::max(taken_down, 1);
    if (stake > 0) game_.module<Works>().shares().own(cell, into, static_cast<int>(whole(stake)));
    return true;
}

void Growth::clear(Cell cell, int units) {
    while (built_.space_left(cell) < units) {
        const Buildings here = leaving_order(built_.buildings_at(cell));
        if (here.empty()) break;
        take_down(here.front());
    }
}

// Turns buildings into the next kind of their line wherever enough people have come to live around them, the most
// crowded first and at most one step at a time.
void Growth::raise_buildings() {
    for (const Line& line : lines())
        for (auto small = line.kinds.rbegin(); small != line.kinds.rend(); ++small) {
            const auto rise = line.rises.find(*small);
            if (rise == line.rises.end()) continue;
            const auto [big, people, only_one] = rise->second;
            if (only_one && tally_.standing(big) > 0) continue;
            std::vector<std::pair<int, int>> ready;
            for (const int flat : tally_.cells_with(*small))
                if (const int near = tally_.nearby(Points::POPULATION, flat); near >= people) ready.emplace_back(-near, flat);
            std::ranges::stable_sort(ready, {}, &std::pair<int, int>::first);
            if (only_one && ready.size() > 1) ready.resize(1);
            for (const auto& [near, flat] : ready) replace(grid().cell(flat), cells_within(grid().cell(flat), 1), *small, 1, big);
        }
}

std::vector<Growth::Traded> Growth::traded() const {
    const Trade& trade = game_.module<Trade>();
    const Market& market = trade.market();
    std::vector<BuildingKind> kinds = all_of<BuildingKind>();
    std::ranges::sort(kinds, {}, place_of);
    std::vector<Traded> found;
    for (const BuildingKind kind : kinds) {
        if (market.of_kind[kind].empty()) continue;
        const Recipe* recipe = recipe_of(kind);
        const std::vector<Need> takes = recipe == nullptr ? std::vector<Need>() : trade.kinds().takes(kind, *recipe, year());
        for (const int at : market.of_kind[kind]) {
            const Group& group = market.groups[static_cast<std::size_t>(at)];
            if (group.count == 0) continue;
            const bool holds = std::ranges::any_of(takes, [&](Need need) {
                const Want* want = market.want_of(group, need);
                return want != nullptr && want->stock > 0;
            });
            found.push_back({grid().flat(group.cell), kind, group.satisfaction.value_or(0.0),
                             group.satisfaction && *group.satisfaction <= 0 && !holds});
        }
    }
    return found;
}

// Buildings of a kind in a cell share what arrives, so they starve all together, and only when none of it arrives and
// nothing is left in stock. As many go as starved all through the months they last.
void Growth::die_out(const std::vector<Traded>& month) {
    std::vector<Taken> dead;
    for (const auto& [flat, kind, share, starving] : month) {
        if (is_undying(kind)) continue;
        if (!starving) {
            starving_[kind].erase(flat);
            continue;
        }
        const int here = tally_.in(flat, kind);
        Starved& starved = starving_[kind][flat];
        starved.fewest = starved.months > 0 ? std::min(starved.fewest, here) : here;
        starved.months += rule.trade_every;
        if (starved.months < dies_after(kind)) continue;
        dead.push_back({grid().cell(flat), kind, starved.fewest});
        starving_[kind].erase(flat);
    }
    for (const auto& [cell, kind, many] : dead) {
        pull_down(cell, kind, many);
        died_out_ += many;
    }
}

void Growth::count_served(const std::vector<Traded>& month) {
    std::vector<Odds::Served> served;
    served.reserve(month.size());
    for (const auto& [flat, kind, share, starving] : month) served.push_back({flat, kind, share});
    odds_.serve(served);
}

}  // namespace rail
