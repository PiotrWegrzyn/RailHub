#include "routes.hpp"

#include <algorithm>
#include <bit>
#include <queue>

#include "../distance.hpp"
#include "../money/prices.hpp"
#include "../tables.hpp"
#include "sites.hpp"

namespace rail {

namespace {

double number_of(const char* name) { return table("routes", name).real(); }

double most_turn() {
    static const double most =
        table("constructions", "MAX_TURN_DEG").real() + table("constructions", "TURN_SLACK_DEG").real();
    return most;
}

std::optional<TrackBed> bed_on(Terrain terrain, Relief relief) {
    if (terrain == Terrain::RIVER || terrain == Terrain::LAKE) return TrackBed::BRIDGE;
    if (terrain == Terrain::SEA) return std::nullopt;
    return relief == Relief::MOUNTAINS ? TrackBed::TUNNEL : TrackBed::GROUND;
}

template <class Each>
void each_track(const Constructions& built, Cell cell, Each each) {
    for (const Construction& one : built.at(cell))
        if (const auto* track = std::get_if<Track>(&one)) each(*track);
}

template <class Each>
void each_bit(std::uint32_t bits, Each each) {
    for (; bits != 0; bits &= bits - 1) each(std::countr_zero(bits));
}

// Whether a piece takes the place of a bridge of another kind, built again from nothing.
bool rebuilt(const Track& piece, const Track& old) { return old.bed == TrackBed::BRIDGE && piece.bridge != old.bridge; }

// The dead end that new track joining at `joined`, between `ends`, turns into: a piece from there to a
// point that leads nowhere and no other piece uses.
std::optional<Track> dead_end(const Constructions& built, const Grid& grid, Cell cell, int joined, Ends ends) {
    const std::vector<Track> pieces = built.track_at(cell);
    for (const Track& piece : pieces) {
        if (!piece.ends_at(joined) || piece.ends == ends) continue;
        const int loose = piece.other_end(joined);
        const bool shared = std::any_of(pieces.begin(), pieces.end(),
                                        [&](const Track& other) { return &other != &piece && other.ends_at(loose); });
        if (!shared && !leads_on(built, grid, cell, loose)) return piece;
    }
    return std::nullopt;
}

// New track laid along old: rails, wires and a guideway if either has them, rails and guideway each as
// wide as the wider. A bridge is built again of the kind picked where that carries the track and may
// stand there, else of the kind the new piece would take where the old one can't carry it.
Track merged(const Track& piece, const Track& old, std::optional<Bridge> picked) {
    Track found = old;
    found.ends = piece.ends;
    found.maglev = piece.maglev || old.maglev;
    found.rails = piece.rails || old.rails;
    found.electric = (piece.electric || old.electric) && found.rails;
    found.width = TrackWidth::SINGLE;
    found.guideway.reset();
    for (const Track* each : {&piece, &old}) {
        if (each->rails || !found.rails) found.width = std::max(found.width, each->width);
        if (each->guideway) found.guideway = std::max(found.guideway.value_or(TrackWidth::SINGLE), *each->guideway);
    }
    if (old.bed == TrackBed::BRIDGE) {
        const auto carried_by = [&](Bridge bridge) {
            return carries(bridge, static_cast<int>(found.width), found.electric, found.maglev);
        };
        const bool flyover = piece.bed == TrackBed::GROUND;
        if (picked && carried_by(*picked) && (!flyover || bridge_kind(*picked).over_track))
            found.bridge = *picked;
        else if (!carried_by(old.bridge))
            found.bridge = std::max(piece.bridge, old.bridge);
    }
    return found.in_order();
}

// The station whose side the piece at this end of the way runs into, where the end is no station
// itself and the way does not turn that one.
std::optional<Cell> side_station(const Constructions& built, const Grid& grid, const Route& route, const Track& piece,
                                 Cell end) {
    if (built.is_stop(end)) return std::nullopt;
    for (const int point : piece.ends) {
        const auto [beyond, entry] = grid.track_exit(piece.cell, point);
        if (!grid.contains(beyond) || route.turns.contains(beyond) || !built.is_stop(beyond)) continue;
        const Ends ends = built.station_ends(beyond);
        if (entry != ends[0] && entry != ends[1]) return beyond;
    }
    return std::nullopt;
}

}  // namespace

bool stands(const Constructions& built, const Track& track) {
    bool found = false;
    each_track(built, track.cell, [&](const Track& one) { found |= one == track; });
    return found;
}

std::optional<Bridge> TrackWish::over_water() const {
    const std::vector<Bridge> kinds = bridge ? std::vector<Bridge>{*bridge} : open;
    for (const Bridge kind : kinds)
        if (carries(kind, static_cast<int>(width), electric, maglev)) return kind;
    return std::nullopt;
}

std::optional<Bridge> TrackWish::flyover() const {
    return bridge && bridge_kind(*bridge).over_track ? bridge : std::nullopt;
}

std::vector<Route::Piece> Route::changes(const Constructions& built) const {
    std::vector<Piece> found;
    for (const Piece& one : pieces)
        if (!stands(built, one.track)) found.push_back(one);
    return found;
}

Planner::Planner(const Land& land, const Constructions& built) : land_(land), built_(built) {
    const Grid& grid = land.grid();
    static const double bend = number_of("BEND_COST"), slack = table("constructions", "TURN_SLACK_DEG").real();
    points_ = grid.track_point_count();
    columns_ = grid.cols() + 2 * BORDER;
    for (const int point : grid.track_ends()) {
        exits_[ANYWHERE] |= Bits{1} << point;
        if (point % 2 == 0)
            edges_ |= Bits{1} << point;
        else
            corners_.push_back(point);
    }
    turns_.assign(static_cast<std::size_t>(points_), std::vector<double>(static_cast<std::size_t>(points_)));
    for (int entry = 0; entry < points_; ++entry)
        for (int exit = 0; exit < points_; ++exit) {
            const auto from = static_cast<std::size_t>(entry), to = static_cast<std::size_t>(exit);
            const double turn = turns_[from][to] = grid.track_turn(entry, exit);
            bends_[from][to] = turn < slack ? 0.0 : bend;
            if (entry != exit && turn <= most_turn() && grid.is_track_end(entry) && grid.is_track_end(exit))
                exits_[from] |= Bits{1} << exit;
        }
    for (const Point step : grid.track_steps()) lengths_.push_back(length_of(step.x, step.y));
    for (int row = 0; row < 2; ++row) {
        const Cell origin = {row, 0};
        const auto offset = [&](Cell to) { return (to.row - origin.row) * columns_ + to.col - origin.col; };
        const auto parity = static_cast<std::size_t>(row);
        for (int point = 0; point < points_; ++point) {
            const Exit exit = grid.track_exit(origin, point);
            if (row == 0) entries_.push_back(exit.point);
            steps_[parity].push_back(offset(exit.cell));
            const std::vector<Cell> sides = grid.track_flanks(origin, point);
            std::array<int, 2> beside{};
            if (!sides.empty()) beside = {offset(sides[0]), offset(sides[1])};
            flanks_[parity].push_back(beside);
        }
    }
    const auto numbered = static_cast<std::size_t>((grid.rows() + 2 * BORDER) * columns_);
    spot_.resize(numbered);
    spot_of_.resize(numbered);
}

Planner::Site& Planner::site(std::uint32_t number) const {
    if (spot_of_[number] != plan_) {
        spot_of_[number] = plan_;
        spot_[number] = static_cast<std::uint32_t>(sites_.size());
        sites_.emplace_back();
    }
    return sites_[spot_[number]];
}

Steps<std::optional<Route>> Planner::plan(Cell start, Cell end, TrackWish wish) {
    if (start == end) co_return std::nullopt;
    wish_ = wish;
    wish_.electric = wish.electric && !wish.maglev;
    water_bridge_ = wish_.over_water();
    auto one = plan_one(start, end);
    while (one.step()) co_yield 0;
    std::optional<Route> route = one.finish();
    if (!route || route->pieces.empty()) co_return route;
    const Grid& grid = land_.grid();
    const auto start_side = side_station(built_, grid, *route, route->pieces.front().track, start);
    const auto end_side = side_station(built_, grid, *route, route->pieces.back().track, end);
    if (!start_side && !end_side) co_return route;
    const Cell from = start_side.value_or(start), to = end_side.value_or(end);
    if (from == to) co_return route;
    auto other = plan_one(from, to);
    while (other.step()) co_yield 0;
    std::optional<Route> into = other.finish();
    co_return into ? into : route;
}

Steps<std::optional<Route>> Planner::plan_one(Cell start, Cell end) {
    static const double detour = number_of("DETOUR_CELLS");
    const Grid& grid = land_.grid();
    start_ = start;
    end_ = end;
    ++plan_;
    sites_.clear();
    if (!grid.contains(start) || !grid.contains(end) || !takes(end) || !takes(start)) co_return std::nullopt;
    from_ = grid.centre(start);
    to_ = grid.centre(end);
    reach_ = distance(from_, to_) + detour;
    const bool from_station = built_.is_stop(start), to_station = built_.is_stop(end);
    ways_out_ = from_station ? station_ways(built_, grid, start) : 0;
    ways_in_ = to_station ? station_ways(built_, grid, end) : 0;

    std::vector<int> joined;
    if (from_station)
        each_bit(ways_out_, [&](int point) { joined.push_back(point); });
    else
        joined = joins(start);
    std::vector<int> last = to_station ? std::vector<int>() : joins(end);
    share_stations(joined, last);
    std::vector<Seed> free;
    for (const int point : joined) free.push_back({point, false});
    if (free.empty()) free.push_back({ANYWHERE, false});
    std::vector<Seed> seeds = free;
    for (const int point : built_.track_points_at(start))
        if (std::find(joined.begin(), joined.end(), point) == joined.end()) seeds.push_back({point, true});

    auto first = search(seeds, last);
    while (first.step()) co_yield 0;
    std::optional<Route> found = first.finish();
    if (!found && (!last.empty() || (!joined.empty() && !from_station))) {
        auto again = search(from_station ? free : std::vector<Seed>{{ANYWHERE, false}}, {});
        while (again.step()) co_yield 0;
        found = again.finish();
    }
    co_return found;
}

Steps<std::optional<Route>> Planner::search(std::vector<Seed> seeds, std::vector<int> joins) {
    constexpr std::uint32_t AT_ONCE = 512;  // states looked at between two stops
    struct Reached {
        double guess;
        std::uint32_t order, key;
        bool operator<(const Reached& other) const {
            return guess != other.guess ? guess > other.guess : order > other.order;
        }
    };
    std::priority_queue<Reached> frontier;
    std::uint32_t order = 0;
    ++search_;
    const std::uint32_t start = number(start_), end = number(end_);
    Bits along = 0;
    for (const Seed& seed : seeds) {
        const std::uint32_t key = start * STATES + static_cast<std::uint32_t>(seed.point);
        frontier.push({0.0, order++, key});
        state(key) = {0.0, NOWHERE, search_, 0};
        if (seed.only_along) along |= Bits{1} << seed.point;
    }
    for (std::uint32_t looked = 1; !frontier.empty(); ++looked) {
        if (looked % AT_ONCE == 0) co_yield 0;
        const std::uint32_t key = frontier.top().key;
        frontier.pop();
        if (state(key).done == search_) continue;
        state(key).done = search_;
        const std::uint32_t index = key / STATES;
        const auto entry = static_cast<std::size_t>(key % STATES);
        if (index == end) {
            if (ways_in_ != 0 && !(ways_in_ >> entry & 1)) continue;
            std::optional<int> out = join(static_cast<int>(entry), joins);
            if (!out && came_along(key)) out = run_on(static_cast<int>(entry));
            if (joins.empty() || out) co_return route(key, out);
            continue;
        }
        const Leaving& leaving = leave(index);
        const Bits runs_on = leaving.laid[entry];
        Bits leads = exits_[entry] & leaving.fits;
        if (index == start && started(key)) {
            if (along >> entry & 1) leads &= runs_on;
            if (ways_out_ != 0) leads = exits_[ANYWHERE] & leaving.fits & ways_out_ & ~(Bits{1} << entry);
        }
        const double so_far = state(key).best;
        const std::vector<int>& steps = steps_[static_cast<std::size_t>(cell(index).row & 1)];
        each_bit(leads, [&](int point) {
            const auto exit = static_cast<std::size_t>(point);
            const std::uint32_t next = index + static_cast<std::uint32_t>(steps[exit]);
            const Site& beyond = site(next);
            const double left = beyond.to_end_known ? beyond.to_end : open(next);
            if (left < 0.0 || !(beyond.enters >> entries_[exit] & 1)) return;
            const double piece = runs_on >> exit & 1 ? leaving.along_cost : leaving.cost;
            const double total = so_far + piece * lengths_[exit] + bends_[entry][exit];
            const std::uint32_t next_key = next * STATES + static_cast<std::uint32_t>(entries_[exit]);
            State& there = state(next_key);
            if (there.seen == search_ && total >= there.best) return;
            there.best = total;
            there.came = key;
            there.seen = search_;
            frontier.push({total + left, order++, next_key});
        });
    }
    co_return std::nullopt;
}

// How far a cell is from the end as the crow flies, taken as the guess of what is left to pay from
// there; below 0 where the way may not go: off the map, too far round, a station other than the end or
// where no track can go.
double Planner::open(std::uint32_t number) {
    const Cell at = cell(number);
    double left = -1.0;
    if (land_.grid().contains(at)) {
        const Point here = land_.grid().centre(at);
        const double to_end = distance(here, to_);
        const bool enterable = built_.is_stop(at) ? at == end_ : cell_cost(at).has_value();
        if (enterable && distance(here, from_) + to_end <= 2 * reach_) left = to_end;
    }
    Site& here = site(number);
    here.to_end_known = true;
    // Under a station's platform track runs along it alone.
    if (const std::optional<Cell> stop = built_.platform_at(at); stop && *stop != at) {
        const Ends ends = built_.station_ends(*stop);
        here.enters = Bits{1} << ends[0] | Bits{1} << ends[1];
    }
    return here.to_end = left;
}

const Planner::Leaving& Planner::leave(std::uint32_t number) {
    static const double along = number_of("REUSE_COST");
    Site& here = site(number);
    Leaving& found = here.leaving;
    if (here.leaving_known) return found;
    here.leaving_known = true;
    const Cell at = cell(number);
    found.laid.fill(0);
    each_track(built_, at, [&](const Track& piece) {
        const auto first = static_cast<std::size_t>(piece.ends[0]), second = static_cast<std::size_t>(piece.ends[1]);
        found.laid[first] = static_cast<std::uint16_t>(found.laid[first] | 1u << second);
        found.laid[second] = static_cast<std::uint16_t>(found.laid[second] | 1u << first);
    });
    const bool station = built_.is_stop(at);
    found.cost = station ? 0.0 : cell_cost(at).value();
    found.along_cost = station ? 0.0 : along;
    found.fits = fits(number);
    if (const std::optional<Cell> stop = built_.platform_at(at); stop && *stop != at) {
        const Ends ends = built_.station_ends(*stop);
        found.fits &= Bits{1} << ends[0] | Bits{1} << ends[1];
    }
    return found;
}

// Through a corner track can only go where the cells on both sides take it on the beds of the cells it
// runs between.
Planner::Bits Planner::fits(std::uint32_t number) const {
    const auto parity = static_cast<std::size_t>(cell(number).row & 1);
    const std::optional<TrackBed> bed = ground(number).bed;
    Bits found = edges_;
    if (!bed) return found;
    const auto beside = [&](int step) -> const Bed& { return ground(number + static_cast<std::uint32_t>(step)); };
    for (const int point : corners_) {
        const std::optional<TrackBed> beyond = beside(steps_[parity][static_cast<std::size_t>(point)]).bed;
        if (!beyond) continue;
        const Bits beds = Bits{1} << static_cast<int>(*bed) | Bits{1} << static_cast<int>(*beyond);
        const auto [left, right] = flanks_[parity][static_cast<std::size_t>(point)];
        if ((beside(left).takes & beside(right).takes & beds) == beds) found |= Bits{1} << point;
    }
    return found;
}

const Planner::Bed& Planner::ground(std::uint32_t number) const {
    Site& here = site(number);
    Bed& found = here.ground;
    if (here.ground_known) return found;
    here.ground_known = true;
    const Cell at = cell(number);
    if (!land_.grid().contains(at) || land_.is_locked(at)) return found;
    const Ground tile = land_.ground(at);
    found.bed = bed_on(tile.terrain, tile.relief);
    for (const TrackBed bed : all_of<TrackBed>())
        if (track_rules_for(tile, bed).can_build) found.takes |= Bits{1} << static_cast<int>(bed);
    if (found.bed && found.takes >> static_cast<int>(*found.bed) & 1)
        found.factor = track_rules_for(tile, *found.bed).cost_factor;
    return found;
}

// What new track in the cell costs the planner, or nothing where none can go.
std::optional<double> Planner::cell_cost(Cell cell) const {
    static const double each = number_of("BUILDING_COST"), by_space = number_of("SPACE_COST");
    const Bed& here = ground(number(cell));
    if (!here.factor || (here.bed == TrackBed::BRIDGE && !water_bridge_)) return std::nullopt;
    // Where the railway lies on small squares of its own, a square takes the place it is part of from the buildings
    // of its cell, unless the railway has that already or the square lies under a street.
    const Constructions& among = built_.ground();
    const bool apart = &among != &built_;
    const Cell home = land_.grid().home(cell);
    const int place = land_.grid().place_of(cell);
    const int needed = !apart ? built_.track_needs(cell, wish_.width)
                              : place >= 0 && !(among.under_rails(home) >> place & 1) ? 1 : 0;
    double moves = 0.0;
    if (needed > among.space_left(home)) {
        const auto leaving = clearing(among, home, needed);
        if (!leaving) return std::nullopt;
        for (const Building& one : *leaving) moves += each + by_space * among.space_of(one.kind);
    }
    return *here.factor + moves;
}

// The points of a cell where laid track or a station carries on beyond it, which new track can join,
// a station no track joins yet from its side too.
std::vector<int> Planner::joins(Cell cell) const {
    std::vector<int> found;
    const Grid& grid = land_.grid();
    each_bit(fits(number(cell)), [&](int point) {
        if (leads_on(built_, grid, cell, point) || turned_way(built_, grid, cell, point)) found.push_back(point);
    });
    return found;
}

// A station both ends of a way could join is left to one of them, unless they come to it from opposite sides: one the
// way starts or ends at to that end, and one beside both to the end where the start joins something else too, or
// else to the start.
void Planner::share_stations(std::vector<int>& from, std::vector<int>& into) const {
    const Grid& grid = land_.grid();
    if (built_.is_stop(start_)) {
        std::erase_if(into, [&](int point) { return grid.track_exit(end_, point).cell == start_; });
        return;
    }
    if (built_.is_stop(end_)) {
        std::erase_if(from, [&](int point) { return grid.track_exit(start_, point).cell == end_; });
        return;
    }
    for (const int out : std::vector<int>(into)) {
        const Exit there = grid.track_exit(end_, out);
        const auto beside = std::ranges::find_if(from, [&](int point) { return grid.track_exit(start_, point).cell == there.cell; });
        if (!built_.is_stop(there.cell) || beside == from.end() || grid.track_exit(start_, *beside).point == grid.opposite(there.point)) continue;
        if (from.size() > 1)
            from.erase(beside);
        else
            std::erase(into, out);
    }
}

// The point the last piece leads out by to join laid track: along track already there if it can, else
// turning as little as it can.
std::optional<int> Planner::join(int entry, const std::vector<int>& joins) const {
    std::optional<int> best;
    std::pair<bool, double> best_of;
    for (const int point : joins) {
        const double turn = turns_[static_cast<std::size_t>(entry)][static_cast<std::size_t>(point)];
        if (point == entry || turn > most_turn()) continue;
        const std::pair<bool, double> each = {built_.track_between(end_, entry, point) == nullptr, turn};
        if (!best || each < best_of) {
            best = point;
            best_of = each;
        }
    }
    return best;
}

// Whether the way came into this state along laid track, or out of a station.
bool Planner::came_along(std::uint32_t key) const {
    if (started(key)) return false;
    const std::uint32_t before = state(key).came;
    const Cell at = cell(before / STATES);
    if (built_.is_stop(at)) return true;
    const int entry = static_cast<int>(before % STATES), out = entries_[key % STATES];
    return entry != ANYWHERE && built_.track_between(at, entry, out) != nullptr;
}

std::optional<int> Planner::run_on(int entry) const {
    std::optional<int> far;
    each_track(built_, end_, [&](const Track& piece) {
        if (!far && piece.ends_at(entry)) far = piece.other_end(entry);
    });
    return far;
}

Route Planner::route(std::uint32_t key, std::optional<int> join) const {
    struct Step {
        Cell cell;
        int entry;
        std::optional<int> out;
    };
    const Grid& grid = land_.grid();
    Route found;
    found.cost = state(key).best;
    std::vector<Step> steps = {{cell(key / STATES), static_cast<int>(key % STATES), std::nullopt}};
    for (; !started(key); key = state(key).came) {
        const std::uint32_t before = state(key).came;
        steps.push_back({cell(before / STATES), static_cast<int>(before % STATES), entries_[key % STATES]});
    }
    std::reverse(steps.begin(), steps.end());
    for (std::size_t i = 0; i < steps.size(); ++i) {
        const Cell at = steps[i].cell;
        const int entry = steps[i].entry;
        const std::optional<int> out = steps[i].out;
        found.cells.push_back(at);
        if (built_.is_stop(at)) continue;
        const TrackBed bed = ground(number(at)).bed.value();
        std::optional<int> joined;
        if (i == 0 && entry != ANYWHERE)
            joined = entry;
        else if (i > 0 && !out)
            joined = join;
        Ends ends;
        if (entry == ANYWHERE)
            ends = loose_end(at, out.value(), bed);
        else if (out)
            ends = {entry, *out};
        else
            ends = join ? Ends{entry, *join} : loose_end(at, entry, bed);
        Route::Piece next = {piece(at, ends, bed), std::nullopt};
        std::optional<Track> old;
        if (const Track* laid = built_.track_between(at, ends[0], ends[1]))
            old = *laid;
        else if (joined)
            old = dead_end(built_, grid, at, *joined, next.track.ends);
        if (old) {
            next.track = merged(next.track, *old, wish_.bridge);
            if (next.track != *old) next.old = old;
        } else {
            next.track = over_track(next.track);
        }
        found.pieces.push_back(next);
    }
    if (found.pieces.empty()) return found;
    std::array<const Route::Piece*, 2> tips = {&found.pieces.front(), &found.pieces.back()};
    if (built_.is_stop(end_)) std::swap(tips[0], tips[1]);
    for (const Route::Piece* tip : tips)
        for (const int point : tip->track.ends)
            if (const auto way = turned_way(built_, grid, tip->track.cell, point))
                found.turns.try_emplace(grid.track_exit(tip->track.cell, point).cell, *way);
    return found;
}

Track Planner::piece(Cell cell, Ends ends, TrackBed bed) const {
    Track found;
    found.cell = cell;
    found.ends = ends;
    found.width = wish_.width;
    found.bed = bed;
    found.electric = wish_.electric;
    found.maglev = wish_.maglev;
    if (bed == TrackBed::BRIDGE) found.bridge = water_bridge_.value_or(Bridge::WOOD);
    found.rails = !wish_.maglev;
    return found.in_order();
}

// The piece on a flyover where the player picked a bridge that goes over track and it would cross that
// in its cell without joining it.
Track Planner::over_track(const Track& piece) const {
    const std::optional<Bridge> bridge = wish_.flyover();
    if (!bridge || piece.bed != TrackBed::GROUND) return piece;
    Track flyover = piece;
    flyover.bed = TrackBed::BRIDGE;
    flyover.bridge = *bridge;
    return !built_.track_at(piece.cell).empty() && !built_.why_not(flyover) ? flyover : piece;
}

// The ends of the piece at an open end of a way: from the point it joins by out the other side, as
// straight as the map allows, along track already there if there is some.
Ends Planner::loose_end(Cell cell, int joined, TrackBed bed) const {
    const Grid& grid = land_.grid();
    const std::vector<double>& turns = turns_[static_cast<std::size_t>(joined)];
    std::vector<int> tried;
    for (const int point : grid.track_ends())
        if (point != joined) tried.push_back(point);
    std::stable_sort(tried.begin(), tried.end(), [&](int a, int b) {
        return turns[static_cast<std::size_t>(a)] < turns[static_cast<std::size_t>(b)];
    });
    const int straight = grid.opposite(joined);
    tried.insert(tried.begin(), straight);
    for (const int point : tried) {
        if (turns[static_cast<std::size_t>(point)] > most_turn()) continue;
        const Track one = piece(cell, {joined, point}, bed);
        // Buildings in the way are moved, so a want of room alone is no reason against it.
        if (built_.track_between(cell, joined, point) || !built_.site_problem(one)) return one.ends;
    }
    return {joined, straight};
}

double route_price(const Constructions& built, const Land& land, const Route& route, int anger, const Shares& shares) {
    const int fine = land.grid().fine();
    double total = 0.0;
    for (const auto& [piece, old] : route.changes(built)) {
        const Ground tile = land.ground(piece.cell);
        total += track_price(piece, tile, fine) - (!old || rebuilt(piece, *old) ? 0.0 : track_price(*old, tile, fine));
    }
    return total + leaving_price(in_the_way(built, route), anger, shares);
}

Buildings in_the_way(const Constructions& built, const Route& route) {
    const std::vector<Route::Piece> changes = route.changes(built);
    if (const Constructions& among = built.ground(); &among != &built) {
        // The railway lies apart, on small squares: every cell gives up the places the new pieces take of it.
        std::vector<std::pair<Cell, unsigned>> cells;
        for (const Route::Piece& change : changes)
            for (const auto& [home, places] : built.footing(change.track)) {
                auto found = std::ranges::find(cells, home, &std::pair<Cell, unsigned>::first);
                if (found == cells.end()) found = cells.insert(found, {home, 0u});
                found->second |= places;
            }
        Buildings leaving;
        for (const auto& [home, places] : cells) {
            const unsigned under = among.under_rails(home) | places;
            const int units = std::popcount(places & ~among.under_rails(home));
            if (const auto here = clearing(among, home, units, nullptr, &under))
                leaving.insert(leaving.end(), here->begin(), here->end());
        }
        return leaving;
    }
    struct Wanted {
        Cell cell;
        int units;
        std::set<int> points;
    };
    std::vector<Wanted> cells;
    for (const Route::Piece& change : changes) {
        const Track& piece = change.track;
        int widest = 0;
        std::set<int> kept;
        each_track(built, piece.cell, [&](const Track& one) {
            if (!change.old || one != *change.old) widest = std::max(widest, static_cast<int>(one.width));
            const bool goes = std::any_of(changes.begin(), changes.end(), [&](const Route::Piece& each) {
                return each.old && *each.old == one;
            });
            if (!goes) kept.insert(one.ends.begin(), one.ends.end());
        });
        const int needed = std::max(0, static_cast<int>(piece.width) - widest);
        auto found = std::find_if(cells.begin(), cells.end(), [&](const Wanted& one) { return one.cell == piece.cell; });
        if (found == cells.end()) found = cells.insert(found, {piece.cell, 0, std::move(kept)});
        found->units = std::max(found->units, needed);
        found->points.insert(piece.ends.begin(), piece.ends.end());
    }
    Buildings leaving;
    for (const Wanted& one : cells)
        if (const auto here = clearing(built, one.cell, one.units, &one.points))
            leaving.insert(leaving.end(), here->begin(), here->end());
    return leaving;
}

std::set<Cell> lay_route(Constructions& built, Room& room, const Route& route) {
    std::set<Cell> changed;
    for (const auto& [cell, ends] : route.turns) {
        if (built.station_ends(cell) == ends) continue;
        if (const Station* found = built.station_at(cell)) {
            Station station = *found;
            built.remove(station);
            station.ends = ends;
            built.build(station);
        } else if (const Annex* beside = built.shed_at(cell)) {
            Annex shed = *beside;
            built.remove(shed);
            shed.ends = ends;
            built.build(shed);
        }
        changed.insert(cell);
    }
    const std::vector<Route::Piece> changes = route.changes(built);
    std::set<Cell> laid_on;
    for (const Route::Piece& change : changes) laid_on.insert(change.track.cell);
    const Constructions& among = built.ground();
    const bool apart = &among != &built;
    std::set<Cell> homes;
    if (apart)
        for (const Cell cell : laid_on) homes.insert(built.land().grid().home(cell));
    for (const auto& [piece, old] : changes) {
        const bool replacing = old && stands(built, *old);
        if (replacing) built.remove(*old);
        if (apart) {
            for (const auto& [home, places] : built.footing(piece)) {
                const unsigned under = among.under_rails(home) | places;
                room.move_aside(home, std::popcount(places & ~among.under_rails(home)), homes, nullptr, &under);
            }
        } else {
            std::set<int> points = built.track_points_at(piece.cell);
            points.insert(piece.ends.begin(), piece.ends.end());
            changed.merge(room.move_aside(piece.cell, built.room_needed(piece), laid_on, &points));
        }
        if (!built.why_not(piece)) {
            built.build(piece);
            changed.insert(piece.cell);
        } else if (replacing) {
            built.build(*old);
        }
    }
    return changed;
}

}  // namespace rail
