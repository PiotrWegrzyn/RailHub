// How the trains run from stop to stop (railroads.sim.railway.Railway.run and what it calls).

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>

#include "../building/building.hpp"
#include "../money/money.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"
#include "sheds.hpp"
#include "trains.hpp"

namespace rail {

namespace {

constexpr double ENDLESS = std::numeric_limits<double>::infinity();
constexpr double SAME_PLACE = 1e-6;

struct Rules {
    double cells_per_month, platform_choice, platform_wait, held_way_cost, reroute_wait, reroute_gain, sand_pickup;
    int reroute_marks;
};
const Rules& rules() {
    const auto real = [](const char* name) { return table("railway", name).real(); };
    static const Rules RULES = {
        real("CELLS_PER_MONTH"), real("PLATFORM_CHOICE"), real("PLATFORM_WAIT"), real("HELD_WAY_COST"),
        real("REROUTE_WAIT"),    real("REROUTE_GAIN"),    table("facilities", "SAND_TOWER_PICKUP").real(),
        static_cast<int>(table("railway", "REROUTE_MARKS").integer())};
    return RULES;
}

Point middle_of(Point a, Point b) { return {(a.x + b.x) / 2, (a.y + b.y) / 2}; }

const std::string& no_way_status(const Engine& engine) {
    return table("railway", engine.electric() ? "NO_ELECTRIFIED_TRACK_ON" : engine.maglev() ? "NO_MAGLEV_TRACK_ON" : "NO_TRACK_ON").text();
}

const std::string& being_set_up() { return table("railway", "BEING_SET_UP").text(); }

std::string gave_way_status(const Train& train) {
    const std::vector<std::string>& names = train.gave_way_to;
    std::string listed;
    for (std::size_t k = 0; k < names.size(); ++k)
        listed += (k == 0 ? "" : k + 1 < names.size() ? ", " : " and ") + names[k];
    return "Gave way to break a deadlock with " + listed;
}

// A way that keeps to an old one up to one of its points and goes on by another from there.
WayPtr spliced(const Way& old, std::size_t at, double speed, const Way& on) {
    std::vector<Point> points(old.points.begin(), old.points.begin() + static_cast<std::ptrdiff_t>(at) + 1);
    points.insert(points.end(), on.points.begin(), on.points.end());
    std::vector<double> speeds(old.speeds.begin(), old.speeds.begin() + static_cast<std::ptrdiff_t>(std::min(at, old.speeds.size())));
    speeds.push_back(speed);
    speeds.insert(speeds.end(), on.speeds.begin(), on.speeds.end());
    return std::make_shared<const Way>(std::move(points), std::move(speeds));
}

double speed_at(const Train& train) {
    const Way& way = *train.path;
    if (way.points.size() < 2 || train.along > way.length()) return 1.0;
    const std::size_t index = way.stretch(train.along);
    return index < way.speeds.size() ? way.speeds[index] : 1.0;
}

}  // namespace

void Trains::roll(double months) {
    std::array<std::vector<Train*>, 2> by_way;
    for (const auto& train : trains_) by_way[train->engine->maglev()].push_back(train.get());
    rails_.begin(by_way[0]);
    guideways_.begin(by_way[1]);
    std::vector<Train*> queue;
    for (const auto& train : trains_) queue.push_back(train.get());
    std::sort(queue.begin(), queue.end(), [](const Train* a, const Train* b) {
        const auto rank = [](const Train& one) { return std::tuple(!one.first, one.asked == 0, one.asked, one.order); };
        return rank(*a) < rank(*b);
    });
    for (Train* train : queue) {
        Signals& own = signals(train->engine->maglev());
        if (months <= 0 && train->path && train->shed != Shed::INSIDE) {
            // While the game is paused a train under way keeps its pace, and only takes up what was done to its track:
            // a way that has to be set anew is, for its signals to show.
            keep_on_track(*train, own);
            if (train->stranded)
                train->status = no_way_status(*train->engine);
            else if (own.lost_way(*train))
                ask_way(*train, own, train->along);
            continue;
        }
        const WayPtr path = train->path;
        const double along = train->along;
        run(*train, months, own);
        own.leave(*train);
        if (train->path && train->path == path && train->along == along) {
            train->stood += months;
        } else {
            train->stood = 0.0;
            train->gave_way_to.clear();
        }
    }
    if (months <= 0) return;
    for (Signals* own : {&rails_, &guideways_})
        for (Train* train : own->untie()) train->status = gave_way_status(*train);
}

void Trains::run(Train& train, double months, Signals& signals) {
    if (!train.path && new_round(train, months)) return;
    if (train.stops.size() < 2) {
        train.status = "Needs two stops";
        train.path.reset();
        train.shed = Shed::NONE;
        return;
    }
    if (!train.path || train.shed == Shed::INSIDE) {
        train.refuelling = std::max(0.0, train.refuelling - months);
        const Stop& leaving = train.leaving();
        if (train.shed == Shed::INSIDE) {
            if (schedules_.holds(train)) {
                train.status = being_set_up();
                return;
            }
            if (!wait_for_load(train, leaving, months)) return;
        } else {
            if (!train.called) calls_.arrive(train, leaving);
            if (!leaving.waits()) {
                train.waiting = 0.0;
                train.shed = Shed::NONE;
            }
            if (train.waiting > 0 && !wait_for_load(train, leaving, months)) return;
        }
    }
    if (!train.path && !set_off(train, months, signals)) return;

    const Engine& engine = *train.engine;
    const double pickup = engine.pickup / game_.clock.seconds_per_month * (train.sanded ? rules().sand_pickup : 1.0);
    const double pace = train.speed_up(months, pickup);
    const double speed = engine.speed * pace;
    const double wanted = train.along + months * rules().cells_per_month * speed_at(train) * pull(train) * speed;
    keep_on_track(train, signals);
    if (train.stranded) {
        train.status = no_way_status(engine);
        train.pace = 0.0;
        return;
    }
    choose_platform(train, signals);
    maybe_reroute(train, signals);
    Train* holder = ask_way(train, signals, wanted);
    const auto [limit, ahead] = signals.limit(train);
    const double allowed = std::min(wanted, limit);
    train.giving_way = nullptr;
    train.status = "Running";
    if (allowed <= train.along) {
        if (ahead != nullptr && ahead->pace > 0) {
            train.status = "Following " + ahead->name;
            train.pace = std::min(train.pace, ahead->pace);
            return;
        }
        const Train* blocker = ahead != nullptr ? ahead : holder;
        train.giving_way = blocker;
        if (!train.gave_way_to.empty())
            train.status = gave_way_status(train);
        else if (ahead != nullptr)
            train.status = "Following " + ahead->name;
        else if (blocker != nullptr)
            train.status = (signals.short_of_room(train) ? "Waiting at a signal for room behind " : "Waiting at a signal for ") + blocker->name;
        else
            train.status = "Waiting at a signal";
        train.pace = 0.0;
        train.waited += months;
        return;
    }
    if (allowed < wanted) {
        train.pace = std::min(train.pace, pace * (allowed - train.along) / (wanted - train.along));
        if (ahead != nullptr) train.status = "Following " + ahead->name;
    }
    train.along = allowed;
    if (train.along < train.path->length()) return;
    train.platform = network_.known_as(network_.cell_at(train.path->points.back()));
    if (train.shed == Shed::GOING) {
        train.came_by.reset();
        train.path = std::make_shared<const Way>(standing_in(network_.grid(), built(), *train.platform, train.stall), train.path->speeds);
        train.along = train.path->length();
        train.pace = 0.0;
        train.shed = Shed::INSIDE;
    } else if (train.shed == Shed::LEAVING) {
        train.came_by = std::move(train.path);
        train.path.reset();
        train.pace = 0.0;
        train.shed = Shed::NONE;
    } else {
        reach_stop(train);
    }
}

// Has the way on set for a train as far as it can be, or puts it in the queue; returns who is in the way.
Train* Trains::ask_way(Train& train, Signals& signals, double reach) {
    const int ask = asks_ + 1;
    Train* holder = signals.let_on(train, ask, reach);
    if (train.asked == ask) asks_ = ask;
    return holder;
}

// Takes a train standing between rounds onto its schedule's changed stops, and keeps one on its way
// to a new schedule's first stop off the map until it gets there; whether it is off the map.
bool Trains::new_round(Train& train, double months) {
    if (Schedule* schedule = schedules_.due(train); schedule != nullptr && between_rounds(train)) schedules_.take_up(train, *schedule);
    if (train.away <= 0) return false;
    train.away -= months;
    if (train.away > 0) {
        train.status = "On its way to " + (train.stops.empty() ? std::string("its first stop") : stations().name(train.stops.front().cell));
        return true;
    }
    train.away = 0.0;
    return false;
}

// Sets a train off from the stop it stands at, if it can go; whether it did.
bool Trains::set_off(Train& train, double months, Signals& signals) {
    if (schedules_.holds(train)) {
        train.status = being_set_up();
        return false;
    }
    const Stop& leaving = train.leaving();
    Cell here = leaving.cell;
    const std::vector<Cell> platforms = built().platforms(leaving.cell);
    if (train.platform && std::find(platforms.begin(), platforms.end(), *train.platform) != platforms.end()) here = *train.platform;
    const Cell there = train.stops[train.bound_index()].cell;
    const Engine& engine = *train.engine;
    const Runs runs = runs_on(engine);
    const WayPtr way = network_.route(here, there, runs);
    if (!way) {
        train.status = no_way_status(engine);
        leave_stuck(train);
        return false;
    }
    const double leg = *network_.route_length(here, there, runs);
    if (engine.tank != 0.0 && whole(leg) > engine.tank) {
        char text[96];
        std::snprintf(text, sizeof text, "Next stop %.0f cells away; it carries fuel for %.0f", leg, engine.tank);
        train.status = text;
        leave_stuck(train);
        return false;
    }
    if (train.refuelling > 0) {
        train.status = "Taking on fuel at " + stations().name(leaving.cell);
        return false;
    }
    if (months <= 0) {
        train.status = "Sets off once time runs";
        return false;
    }
    const double fuel = engine.cell_cost * *network_.fuel_length(here, there, runs);
    if (fuel > 0) money().spend(fuel, name_of(engine.fuel));
    train.leg = -fuel;
    train.path = way;
    train.along = 0.0;
    train.pace = 0.0;
    train.queued = 0;
    train.status = "Running";
    train.leg_length = 0.0;
    train.reroute_marks = 0;
    train.reroute_waits = 0;
    calls_.leave_behind(train, leaving);
    if (!train.cars().empty() && !leaving.refuel_only) {
        const double trips = sum_of(train.cars(), [&](const Car& car) { return trip_price(car, engine); });
        money().spend(trips, "car trips");
        train.leg -= trips;
    }
    train.takings += train.leg;
    if (const std::vector<Cell> bound = cells_of(there); bound.size() > 1) take_quickest(train, signals, bound);
    return true;
}

void Trains::reach_stop(Train& train) {
    const Stop& stop = train.stops[train.bound_index()];
    double worth = 0.0;
    if (!stop.refuel_only) worth = sum_of(cargo_worth(train), [](double one) { return one; });
    train.takings += worth;
    schedules_.ridden(train, train.leaving_index(), train.leg + worth);
    calls_.arrive(train, stop);
    train.refuelling = train.engine->refuel_seconds(static_cast<int>(train.cars().size())) / game_.clock.seconds_per_month;
    ++train.arrivals;
    train.heading = static_cast<int>((static_cast<std::size_t>(train.heading) + 1) % train.stops.size());
    if (train.heading == 1) {
        train.last_round = train.takings;
        train.takings = 0.0;
    }
    train.came_by = std::move(train.path);
    train.path.reset();
    train.pace = 0.0;
    train.waited = 0.0;
    train.first = false;
    if (train.heading == 1 && train.schedule != nullptr) schedules_.settle(*train.schedule);
}

// Has a train waiting for its cars to fill at a stop load what the station holds; whether it moves
// on: full, it sets off; short of a full load with an engine shed at the station, it goes there and
// waits in it until the station holds enough to fill it.
bool Trains::wait_for_load(Train& train, const Stop& stop, double months) {
    if (train.shed == Shed::INSIDE) {
        if (!train.platform || built().shed_at(*train.platform) == nullptr) {
            train.path.reset();
            train.shed = Shed::NONE;
            return false;
        }
        if (!calls_.short_of_load(train, stop)) return out_of_shed(train, stop.cell);
        train.waiting -= months;
        train.status = "Waiting in the engine shed at " + stations().name(stop.cell);
        return false;
    }
    calls_.load(train, stop);
    if (calls_.loaded(train, stop)) {
        train.waiting = 0.0;
        train.shed = Shed::NONE;
        return true;
    }
    if (const auto shed = built().shed_of(main_of(stop.cell)))
        if (const auto stall = free_stall(*shed); stall && calls_.short_of_load(train, stop) && to_shed(train, *shed, *stall)) return true;
    train.waiting -= months;
    train.status = "Loading at " + stations().name(stop.cell);
    return false;
}

std::optional<int> Trains::free_stall(Cell shed) {
    std::set<int> taken;
    for (const auto& train : trains_)
        if ((train->shed == Shed::GOING || train->shed == Shed::INSIDE) &&
            (train->platform == shed || (train->path && network_.known_as(network_.cell_at(train->path->points.back())) == shed)))
            taken.insert(train->stall);
    for (const int stall : stalls(stations().shed_level(shed)))
        if (!taken.count(stall)) return stall;
    return std::nullopt;
}

bool Trains::to_shed(Train& train, Cell shed, int stall) {
    const Cell start = train.platform && built().is_stop(*train.platform) ? *train.platform : train.leaving().cell;
    const WayPtr way = network_.route(start, shed, runs_on(*train.engine));
    if (!way) return false;
    train.path = way;
    train.along = 0.0;
    train.pace = 0.0;
    train.shed = Shed::GOING;
    train.stall = stall;
    train.status = "Running";
    return true;
}

// Out of its stall's door, across the turntable and out along the shed's lead.
bool Trains::out_of_shed(Train& train, Cell station) {
    const Cell shed = *train.platform;
    const WayPtr way = network_.route(shed, station, runs_on(*train.engine));
    if (!way) return false;
    const auto [back, door, turntable] = stall_way(network_.grid(), built(), shed, train.stall);
    std::vector<Point> points = {back, door, turntable};
    points.insert(points.end(), way->points.begin() + 1, way->points.end());
    std::vector<double> speeds = {way->speeds.front(), way->speeds.front()};
    speeds.insert(speeds.end(), way->speeds.begin(), way->speeds.end());
    train.path = std::make_shared<const Way>(std::move(points), std::move(speeds));
    train.pace = 0.0;
    train.shed = Shed::LEAVING;
    train.status = "Running";
    return true;
}

// A train that can't set off takes up its schedule's changed stops at once, rather than wait for a
// round it can't finish.
void Trains::leave_stuck(Train& train) {
    if (train.schedule == nullptr) return;
    schedules_.settle(*train.schedule);
    if (schedules_.due(train) != nullptr) schedules_.take_up(train, *train.schedule);
}

// ---- the way

std::vector<Cell> Trains::cells_of(Cell stop) const { return built().station_cells(main_of(stop)); }

bool Trains::outside(const Way& way, std::size_t stretch) {
    return !network_.in_stop(middle_of(way.points[stretch], way.points[stretch + 1]));
}

// Looks again for the quickest platform of the station a train is bound for as the way set for it
// comes near the end of its path, and every so often as it waits at a signal.
void Trains::choose_platform(Train& train, Signals& signals) {
    const bool blocked = train.giving_way != nullptr;
    if (train.shed != Shed::NONE || (train.path->length() - train.cleared > rules().platform_choice && !blocked)) return;
    const std::pair<double, int> check = {std::nearbyint(train.cleared * 1e6) / 1e6,
                                          blocked ? static_cast<int>(train.waited / rules().platform_wait) : -1};
    if (train.platform_check == check) return;
    train.platform_check = check;
    if (const std::vector<Cell> cells = cells_of(train.stops[train.bound_index()].cell); cells.size() > 1) take_quickest(train, signals, cells);
}

// Once track has changed, finds the train a new way on if the way set for it runs where track is no
// longer laid; while none leads on it is stranded until track changes again.
void Trains::keep_on_track(Train& train, Signals& signals) {
    const int version = built().railway_version();
    if (train.laid_for == version) return;
    if (!train.path || still_laid(train)) {
        train.laid_for = version;
        train.stranded = false;
        return;
    }
    std::vector<Cell> cells;
    if (train.shed == Shed::GOING)
        cells = {network_.known_as(network_.cell_at(train.path->points.back()))};
    else
        cells = cells_of(train.stops[train.shed == Shed::LEAVING ? train.leaving_index() : train.bound_index()].cell);
    bool looked = take_quickest(train, signals, cells, true);
    if ((train.stranded || !looked) && set_off_again(train, signals, cells)) {
        looked = true;
        train.stranded = false;
    }
    if (looked) train.laid_for = version;
}

// Sets a train still partly in the station it set off from off again from its platform the quickest
// way, giving up the track it holds, as its way on is gone; whether there was a way.
bool Trains::set_off_again(Train& train, Signals& signals, const std::vector<Cell>& cells) {
    const WayPtr path = train.path;
    if (train.shed != Shed::NONE || path->points.size() < 2) return false;
    std::optional<double> out;
    for (std::size_t k = 0; k + 1 < path->points.size() && !out; ++k)
        if (outside(*path, k)) out = path->ends()[k];
    if (!out || train.along - train.length() >= *out - SAME_PLACE) return false;
    const WayPtr way = network_.route(network_.known_as(network_.cell_at(path->points.front())), train.stops[train.bound_index()].cell, runs_on(*train.engine));
    if (!way) return false;
    train.path.reset();
    signals.leave(train);
    train.path = way;
    train.claims_for = way;
    train.along = 0.0;
    train.pace = 0.0;
    if (cells.size() > 1) take_quickest(train, signals, cells);
    return true;
}

// Whether the way set for the train runs on what is built now from the cell its front is in to the
// station it is bound for.
bool Trains::still_laid(const Train& train) {
    const Way& way = *train.path;
    if (!built().main_station(network_.known_as(network_.cell_at(way.points.back())))) return false;
    for (std::size_t k = 1; k + 1 < way.points.size(); ++k) {
        if (way.ends()[k + 1] < train.along) continue;
        const Cell cell = network_.cell_at(way.points[k]);
        if (distance(way.points[k], network_.grid().centre(cell)) > SAME_PLACE) continue;
        const int entry = network_.entry_point(cell, way.points[k - 1]), exit = network_.entry_point(cell, way.points[k + 1]);
        if (!network_.leads(cell, entry, exit, runs_on(*train.engine))) return false;
    }
    return true;
}

// Looks for a quicker way on as half, a quarter and an eighth of the way set for the train as it set
// off are left, and every so often as it waits at signals.
void Trains::maybe_reroute(Train& train, Signals& signals) {
    if (train.shed != Shed::NONE || train.path->points.size() < 2) return;
    const double length = train.path->length();
    if (train.leg_length == 0.0) train.leg_length = length;
    const double left = length - train.along;
    bool due = false;
    while (train.reroute_marks < rules().reroute_marks && left <= train.leg_length / std::ldexp(1.0, train.reroute_marks + 1)) {
        ++train.reroute_marks;
        due = true;
    }
    const int waits = static_cast<int>(train.waited / rules().reroute_wait);
    if (train.giving_way != nullptr && waits > train.reroute_waits) {
        train.reroute_waits = waits;
        due = true;
    }
    if (due) reroute(train, signals);
}

// Sets the train a way on from the end of the track it holds to any platform of the station it is
// bound for, round track other trains hold, if it costs enough less than the way set for it now:
// each way its length, more for each cell of it another train holds, and the way on from there to
// the stop after.
void Trains::reroute(Train& train, Signals& signals) {
    const auto held = held_end(train);
    if (!held) return;
    const std::size_t at = *held;
    const WayPtr path = train.path;
    const std::vector<Cell> cells = cells_of(train.stops[train.bound_index()].cell);
    const Cell bound = network_.known_as(network_.cell_at(path->points.back()));
    const auto among = [&](Cell cell) { return std::find(cells.begin(), cells.end(), network_.known_as(cell)) != cells.end(); };
    if (!among(bound)) return;
    const Cell after = train.stops[(static_cast<std::size_t>(train.heading) + 1) % train.stops.size()].cell;
    const Grid& grid = network_.grid();
    const double held_cost = rules().held_way_cost;
    const auto onward = [&](Cell platform) { return onward_held_cost(train, signals, platform, after); };
    const auto extra = [&](Cell cell, int entry, int exit) {
        const Point centre = grid.centre(cell);
        const auto mark = [&](int end) {
            const Point step = grid.track_steps()[static_cast<std::size_t>(end)];
            return mark_of({centre.x + step.x / 2, centre.y + step.y / 2});
        };
        return signals.blocked(train, grid.flat(cell), {mark(entry), mark(exit)}) ? held_cost : 0.0;
    };
    Sum rest;
    for (std::size_t k = at + 1; k < path->points.size(); ++k) rest += distance(path->points[k - 1], path->points[k]);
    double now = rest;
    const double start = path->ends()[at] - SAME_PLACE;
    double blocked = 0.0;
    for (const Pass& one : passes(network_, *path))
        if (one.start >= start && !among(grid.cell(one.cell)) && signals.blocked(train, one.cell, across(one))) blocked += held_cost;
    now += blocked;
    now += onward(bound);
    const Cell cell = network_.cell_at(middle_of(path->points[at], path->points[at + 1]));
    const int entry = network_.entry_point(cell, path->points[at]);
    double least = ENDLESS;
    WayPtr best;
    for (const auto& [target, cost, way] : network_.ways_avoiding(cell, entry, cells, extra, runs_on(*train.engine), now)) {
        const double total = distance(path->points[at], way->points.front()) + cost + onward(target);
        if (!best || total < least) {
            least = total;
            best = way;
        }
    }
    if (!best || least > now * rules().reroute_gain) return;
    if (std::equal(path->points.begin() + static_cast<std::ptrdiff_t>(at) + 1, path->points.end(), best->points.begin(), best->points.end(),
                   [](Point a, Point b) { return a.x == b.x && a.y == b.y; }))
        return;
    train.path = spliced(*path, at, network_.speed_in(cell), *best);
    train.claims_for = train.path;
}

// Where on its path the track the train holds ends and it may be set another way on from; nothing
// while it is still in the station it left or holds track only part of the way into a cell.
std::optional<std::size_t> Trains::held_end(const Train& train) {
    const Way& way = *train.path;
    for (std::size_t k = 0; k + 1 < way.points.size(); ++k) {
        if (way.ends()[k] < train.cleared - SAME_PLACE || !outside(way, k)) continue;
        if (way.ends()[k] > train.cleared + SAME_PLACE && train.cleared > 0) return std::nullopt;
        return k;
    }
    return std::nullopt;
}

// Sets the train the quickest way on from the end of the track it holds to one of a station's cells
// and from it to the stop after, only if it ends elsewhere than the way set now; unless that one is
// `lost`: then from where the train came into the cell its front is in, as the track there may have
// changed too. Whether it looked for one: not while the train is still in the station it left.
bool Trains::take_quickest(Train& train, Signals& signals, const std::vector<Cell>& cells, bool lost) {
    const WayPtr path = train.path;
    const std::vector<Point>& points = path->points;
    std::optional<std::size_t> found;
    if (lost) {
        for (std::size_t k = points.size() - 1; k-- > 1 && !found;)
            if (path->ends()[k] <= train.along + SAME_PLACE &&
                distance(points[k], network_.grid().centre(network_.cell_at(points[k]))) > SAME_PLACE && outside(*path, k))
                found = k;
    } else {
        for (std::size_t k = 0; k + 1 < points.size() && !found; ++k)
            if (path->ends()[k] >= train.cleared - SAME_PLACE && outside(*path, k)) found = k;
        if (found && path->ends()[*found] > train.cleared + SAME_PLACE && train.cleared > 0) return true;
    }
    if (!found) return false;
    const std::size_t at = *found;
    const Cell cell = network_.cell_at(middle_of(points[at], points[at + 1]));
    const int entry = network_.entry_point(cell, points[at]);
    const Runs runs = runs_on(*train.engine);
    const Cell after = train.stops[(static_cast<std::size_t>(train.heading) + 1) % train.stops.size()].cell;
    double least = ENDLESS;
    WayPtr best;
    Cell best_target;
    for (const Cell target : cells) {
        const WayPtr way = network_.way_on(cell, entry, target, runs);
        if (!way) continue;
        Sum length;
        for (std::size_t k = 1; k < way->points.size(); ++k) length += distance(way->points[k - 1], way->points[k]);
        std::vector<Point> along = {points[at]};
        along.insert(along.end(), way->points.begin(), way->points.end());
        double cost = length;
        cost += rules().held_way_cost * blocked_along(train, signals, along, cells);
        cost += onward_held_cost(train, signals, target, after);
        if (!best || cost < least) {
            least = cost;
            best = way;
            best_target = target;
        }
    }
    if (!best && lost) {
        train.stranded = true;
        return true;
    }
    if (!best || (!lost && best_target == network_.known_as(network_.cell_at(points.back())))) return true;
    train.stranded = false;
    train.path = spliced(*path, at, network_.speed_in(cell), *best);
    if (lost)
        train.claims_for.reset();
    else
        train.claims_for = train.path;
    return true;
}

Cell Trains::arrival_platform(Cell before, Cell station, Cell after, const Engine& engine) {
    const std::vector<Cell> cells = cells_of(station);
    if (cells.size() < 2) return station;
    double least = ENDLESS;
    Cell best = cells.front();
    for (const Cell cell : cells) {
        const double cost = network_.route_length(before, cell, runs_on(engine)).value_or(ENDLESS) + onward_cost(cell, after, engine);
        if (cost < least) {
            least = cost;
            best = cell;
        }
    }
    return best;
}

double Trains::onward_cost(Cell platform, Cell after, const Engine& engine) {
    if (main_of(platform) == main_of(after)) return 0.0;
    return network_.route_length(platform, after, runs_on(engine)).value_or(ENDLESS);
}

double Trains::onward_held_cost(const Train& train, const Signals& signals, Cell platform, Cell after) {
    const double cost = onward_cost(platform, after, *train.engine);
    if (main_of(platform) == main_of(after)) return cost;
    const WayPtr way = network_.route(platform, after, runs_on(*train.engine));
    return way ? cost + rules().held_way_cost * blocked_along(train, signals, way->points, {}) : cost;
}

// How many cells a way through these points crosses, apart from those in `skip`, where other trains
// hold track this way across the cell can't share.
int Trains::blocked_along(const Train& train, const Signals& signals, const std::vector<Point>& points, const std::vector<Cell>& skip) {
    const Grid& grid = network_.grid();
    int count = 0;
    for (std::size_t k = 1; k + 1 < points.size(); ++k) {
        const Cell cell = network_.cell_at(points[k]);
        if (std::find(skip.begin(), skip.end(), network_.known_as(cell)) != skip.end() || distance(points[k], grid.centre(cell)) > SAME_PLACE) continue;
        count += signals.blocked(train, grid.flat(cell), {mark_of(points[k - 1]), mark_of(points[k + 1])});
    }
    return count;
}

double Trains::way_months(const Engine& engine, Cell here, Cell there) {
    const WayPtr way = network_.route(here, there, runs_on(engine));
    double cells = 0.0;
    if (!way) {
        cells = distance(network_.middle(here), network_.middle(there));
    } else {
        Sum slowed;
        for (std::size_t k = 1; k < way->points.size() && k <= way->speeds.size(); ++k) {
            const double speed = way->speeds[k - 1];
            slowed += distance(way->points[k - 1], way->points[k]) / (speed != 0.0 ? speed : 1.0);
        }
        cells = slowed;
    }
    return cells / (rules().cells_per_month * engine.speed);
}

std::optional<Trains::Spot> Trains::spot(const Train& train, double back) const {
    if (!train.path || train.path->points.size() < 2 || train.along - back < 0) return std::nullopt;
    const Way& way = *train.path;
    const double along = train.along - back;
    const std::size_t k = way.stretch(along);
    const Point a = way.points[k], b = way.points[k + 1];
    const double length = way.ends()[k + 1] - way.ends()[k];
    const double share = length != 0.0 ? std::min(1.0, (along - way.ends()[k]) / length) : 0.0;
    return Spot{{a.x + (b.x - a.x) * share, a.y + (b.y - a.y) * share}, {b.x - a.x, b.y - a.y}};
}

}  // namespace rail
