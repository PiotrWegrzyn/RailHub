#include "before_play.hpp"

#include <algorithm>
#include <cmath>

#include "../building/clearing.hpp"
#include "../money/boards.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"

namespace rail {

namespace {

int history_start() {
    static const int YEAR = static_cast<int>(table("clock", "HISTORY_START").integer());
    return YEAR;
}

int history_step() {
    static const int MONTHS = static_cast<int>(table("seeding", "HISTORY_STEP").integer());
    return MONTHS;
}

Value empty_start(const Value& land, const Value& boards, const Luck& luck) {
    Dict start = {{"title", ""},
                  {"land", land},
                  {"built", Dict{{"cells", List()}}},
                  {"clock", Dict{{"first_year", history_start()},
                                 {"months", 0},
                                 {"seconds", 0.0},
                                 {"seconds_per_month", table("clock", "SECONDS_PER_MONTH")},
                                 {"speed", 1},
                                 {"paused", true}}},
                  {"growth", Growth::begun(luck, Value(), {})}};
    if (boards) start.set("tiles", boards);
    return start;
}

// The kinds every map keeps a few of that land bought keeps too, picked at random.
std::set<BuildingKind> some_top_ups(Luck& luck) {
    static const double SHARE = table("land", "TOP_UP_SHARE").real();
    std::vector<BuildingKind> kinds;
    for (const Line& line : lines())
        if (is_key(line.first()) || ((line.from_year > 0 || kind_era(line.first()) > 1) && !is_one_off(line.first()))) kinds.push_back(line.first());
    std::ranges::sort(kinds, {}, name_of<BuildingKind>);
    std::set<BuildingKind> found;
    for (const int at : luck.some_of(static_cast<int>(kinds.size()), static_cast<int>(whole(static_cast<double>(kinds.size()) * SHARE))))
        found.insert(kinds[static_cast<std::size_t>(at)]);
    return found;
}

}  // namespace

NewLand grow_new_land(Game& game, const Land& bare) {
    Growth& growth = game.module<Growth>();
    Luck luck = growth.luck();
    GrowthRule rule;
    rule.top_ups = some_top_ups(luck);
    rule.orders_share = table("land", "TOP_UP_SHARE").real();
    Dict boards;
    game.module<Boards>().save(boards);
    NewLand found{std::make_unique<BeforePlay>(bare.start(), boards.at("tiles"), luck, growth.year(), std::move(rule)), growth.novelties()};
    while (!found.history->over()) found.history->step();
    found.novelties.on_new_land(found.history->growth(), growth.year(), game.clock.first_year, found.history->growth().luck());
    return found;
}

BeforePlay::BeforePlay(const Value& land, const Value& boards, Luck luck, int until, GrowthRule rule)
    : game_(std::make_unique<Game>(empty_start(land, boards, luck))), months_((until - history_start()) * 12), left_(months_) {
    if (!boards) game_->module<Boards>().turn_until(until);
    game_->module<Boards>().stand_at(history_start());
    rule.trade_every = rule.forests_every = history_step();
    rule.history = false;
    growth().rule = std::move(rule);
    growth().lay_garrisons();
}

double BeforePlay::share() const { return months_ == 0 ? 1.0 : 1.0 - static_cast<double>(left_) / months_; }

void BeforePlay::step() {
    const int months = std::min(history_step(), left_);
    const int people = growth().census().population(), before = game_->clock.year();
    growth().live_through(months);
    for (int ended = before; ended < game_->clock.year(); ++ended) people_.emplace_back(ended, people);
    left_ -= months;
    if (left_ == 0) growth().muster_garrisons();
}

void Growth::live_through(int months) {
    const int before = game_.clock.months;
    game_.clock.months += months;
    game_.module<Boards>().stand_at(game_.clock.year());
    game_.module<Trade>().forget_year();
    const auto reached = [&](int every) { return game_.clock.months / every > before / every; };
    follow();
    if (reached(rule.trade_every)) trade_first();
    if (reached(12)) {
        build_power_plants();
        order();
        top_up();
    }
    if (reached(rule.forests_every)) change_forests(rule.forests_every);
    grow(months);
}

void Growth::trade_first() {
    follow();
    crowd_out();
    game_.module<Trade>().trade_once();
    live_on_trade();
}

// A few patches of land off the mountains, kept apart so that they lie all over the map, each grown a cell at a time.
void Growth::lay_garrisons() {
    const auto whole_of = [](const Value& range, int at) { return static_cast<int>(range[at].integer()); };
    static const Value PATCHES = table("garrisons", "GARRISONS"), SIZE = table("happenings", "GARRISON_SIZE");
    static const double SPREAD = table("garrisons", "SPREAD").real();
    const auto between = [&](const Value& range) {
        return whole_of(range, 0) + static_cast<int>(luck_.below(static_cast<std::uint32_t>(whole_of(range, 1) - whole_of(range, 0) + 1)));
    };
    const auto allowed = [&](Cell cell) {
        const Ground ground = land_.ground(cell);
        return ground.terrain == Terrain::LAND && ground.relief != Relief::MOUNTAINS;
    };
    const int wanted = between(PATCHES);
    std::vector<Cell> free;
    for (int flat = 0; flat < grid().count(); ++flat)
        if (const Cell cell = grid().cell(flat); allowed(cell)) free.push_back(cell);
    const double spacing = std::min(SPREAD * std::sqrt(static_cast<double>(land_cells_) / wanted),
                                    std::sqrt(static_cast<double>(free.size()) / wanted));
    for (int left = wanted; left > 0 && !free.empty(); --left) {
        const Cell middle = free[luck_.below(static_cast<std::uint32_t>(free.size()))];
        const int size = between(SIZE);
        garrisons_.insert(middle);
        std::vector<Cell> edge = {middle};
        for (int laid = 1; laid < size && !edge.empty();) {
            const auto at = edge.begin() + luck_.below(static_cast<std::uint32_t>(edge.size()));
            std::vector<Cell> open;
            for (const Cell near : grid().neighbours(*at))
                if (allowed(near) && !garrisons_.contains(near)) open.push_back(near);
            if (open.empty()) {
                edge.erase(at);
                continue;
            }
            edge.push_back(open[luck_.below(static_cast<std::uint32_t>(open.size()))]);
            garrisons_.insert(edge.back());
            ++laid;
        }
        const Point here = grid().centre(middle);
        std::erase_if(free, [&](Cell cell) {
            const Point there = grid().centre(cell);
            return std::hypot(there.x - here.x, there.y - here.y) < spacing;
        });
    }
}

// Each patch of military ground gets a base and its outposts, in the first of its cells with room for each, taken in
// one order for all of them.
void Growth::muster_garrisons() {
    static const int OUTPOSTS = static_cast<int>(table("seeding", "STARTING_OUTPOSTS").integer());
    if (year() < line_of(BuildingKind::OUTPOST)->from_year) return;
    std::set<Cell> seen;
    for (const Cell start : garrisons_) {
        if (!seen.insert(start).second) continue;
        std::vector<Cell> patch, edge = {start};
        while (!edge.empty()) {
            const Cell here = edge.back();
            edge.pop_back();
            patch.push_back(here);
            for (const Cell near : grid().neighbours(here))
                if (garrisons_.contains(near) && seen.insert(near).second) edge.push_back(near);
        }
        std::ranges::sort(patch);
        int wanted = 0;
        for (const int at : luck_.permutation(static_cast<int>(patch.size()))) {
            const Building building = {patch[static_cast<std::size_t>(at)], wanted == 0 ? BuildingKind::BASE : BuildingKind::OUTPOST};
            if (wanted > OUTPOSTS) break;
            if (built_.why_not(building)) continue;
            build(building);
            ++wanted;
        }
    }
}

}  // namespace rail
