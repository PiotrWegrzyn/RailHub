#include "network.hpp"

#include <algorithm>
#include <cmath>

#include "../sums.hpp"

namespace rail {

namespace {

// So many searches are kept until the track changes; the ways found are the same without them.
constexpr std::size_t MOST_SEARCHES = 1500;

Point middle_of(Point a, Point b) { return {(a.x + b.x) / 2, (a.y + b.y) / 2}; }

}  // namespace

void Network::renew() {
    if (version_ == built_.railway_version()) return;
    version_ = built_.railway_version();
    searches_.clear();
    routes_.clear();
    route_lengths_.clear();
    fuel_lengths_.clear();
    connected_.reset();
    nodes_.clear();
    places_.assign(static_cast<std::size_t>(grid().count()), -1);
    if (lengths_.empty())
        for (const Point& step : grid().track_steps()) lengths_.push_back(length_of(step.x, step.y));
    const auto add = [&](Cell cell) {
        int& place = places_[static_cast<std::size_t>(grid().flat(cell))];
        if (place >= 0) return;
        place = static_cast<int>(nodes_.size());
        Node node;
        node.cell = cell;
        node.shed = built_.shed_at(cell) != nullptr;
        node.stop = node.shed || built_.station_at(cell) != nullptr;
        if (node.stop) node.ends = built_.station_ends(cell);
        for (const Construction& one : built_.at(cell))
            if (const Track* piece = std::get_if<Track>(&one))
                node.pieces.push_back({piece->ends, piece->electric, piece->maglev, piece->rails});
        nodes_.push_back(std::move(node));
    };
    for (const Cell cell : built_.every_station_cell()) add(cell);
    for (const Annex& one : built_.every_annex())
        if (built_.shed_at(one.cell) != nullptr) add(one.cell);
    for (const Track& piece : built_.track()) add(piece.cell);
    for (Node& node : nodes_) {
        const auto main = built_.main_station(node.cell);
        if (!main) continue;
        const std::vector<Cell> cells = built_.station_cells(*main);
        if (cells.size() < 2) continue;
        const std::vector<Cell> near = grid().neighbours(node.cell);
        for (const Cell other : cells)
            if (other != node.cell && std::find(near.begin(), near.end(), other) != near.end())
                node.beside.push_back(node_of(other));
    }
}

int Network::node_of(Cell cell) const {
    return grid().contains(cell) ? places_[static_cast<std::size_t>(grid().flat(cell))] : -1;
}

bool Network::joins(int node, int entry) const {
    if (node < 0) return false;
    const Node& here = nodes_[static_cast<std::size_t>(node)];
    if (here.stop) return here.ends[0] == entry || here.ends[1] == entry;
    return std::any_of(here.pieces.begin(), here.pieces.end(),
                       [&](const Piece& one) { return one.ends[0] == entry || one.ends[1] == entry; });
}

// The points a train that came in by `entry` can leave a cell by: either end of a stop, turning
// round there or not; else the other end of each piece of track it runs on that starts there.
template <class Take>
void Network::each_exit(const Node& node, int entry, Runs runs, Take take) const {
    if (node.stop) {
        take(node.ends[0]);
        take(node.ends[1]);
        return;
    }
    if (entry == NOWHERE) return;
    for (const Piece& piece : node.pieces) {
        if (piece.ends[0] != entry && piece.ends[1] != entry) continue;
        if ((runs.electric && !piece.electric) || !(runs.maglev ? piece.maglev : piece.rails)) continue;
        take(piece.ends[0] == entry ? piece.ends[1] : piece.ends[0]);
    }
}

std::optional<Network::Arrived> Network::reach(int start, int entry, const std::vector<int>& arrivals, Runs runs) {
    if (start < 0) return std::nullopt;
    if (searches_.size() >= MOST_SEARCHES) searches_.clear();
    Search& search = searches_[key(start, entry, runs)];
    if (search.first.empty()) {
        search.first.resize(nodes_.size());
        search.seen.resize(nodes_.size());
        search.open.push_back({0.0, search.count++, start, entry, -1});
    }
    const Reached* nearest = nullptr;
    int arrival = -1;
    for (const int one : arrivals) {
        const Reached& found = search.first[static_cast<std::size_t>(one)];
        if (found.order >= 0 && (nearest == nullptr || found.order < nearest->order)) {
            nearest = &found;
            arrival = one;
        }
    }
    if (nearest != nullptr) return Arrived{trail_of(search.taken, nearest->last), arrival};
    const auto push = [&](double cost, int node, int into, int before, int from, int exit) {
        search.taken.push_back({before, from, exit});
        search.open.push_back({cost, search.count++, node, into, static_cast<int>(search.taken.size()) - 1});
        std::push_heap(search.open.begin(), search.open.end());
    };
    while (!search.open.empty()) {
        std::pop_heap(search.open.begin(), search.open.end());
        const Open now = search.open.back();
        search.open.pop_back();
        const auto at = static_cast<std::size_t>(now.node);
        const Node& here = nodes_[at];
        bool arrived = false;
        if (now.last >= 0 && search.first[at].order < 0) {
            search.first[at] = {search.order++, now.entry, now.last};
            arrived = std::find(arrivals.begin(), arrivals.end(), now.node) != arrivals.end();
        }
        const auto bit = static_cast<std::uint16_t>(1u << (now.entry + 1));
        if (!(search.seen[at] & bit)) {
            search.seen[at] |= bit;
            if (now.last < 0 || !here.shed) {
                for (const int beside : here.beside) push(now.cost + 1.0, beside, NOWHERE, now.last, now.node, CROSSING);
                each_exit(here, now.entry, runs, [&](int exit) {
                    const Exit beyond = grid().track_exit(here.cell, exit);
                    const int next = node_of(beyond.cell);
                    if (!joins(next, beyond.point)) return;
                    push(now.cost + lengths_[static_cast<std::size_t>(exit)], next, beyond.point, now.last, now.node, exit);
                });
            }
        }
        if (arrived) return Arrived{trail_of(search.taken, now.last), now.node};
    }
    return std::nullopt;
}

std::vector<Network::Step> Network::trail_of(const std::vector<Step>& taken, int last) {
    std::vector<Step> trail;
    for (; last >= 0; last = taken[static_cast<std::size_t>(last)].before) trail.push_back(taken[static_cast<std::size_t>(last)]);
    std::reverse(trail.begin(), trail.end());
    return trail;
}

// The middle of each cell a way passes and where it leaves it.
std::vector<Point> Network::points_of(const Arrived& found) const {
    const int start = found.trail.front().node;
    const auto& steps = grid().track_steps();
    std::vector<Point> points = {grid().centre(nodes_[static_cast<std::size_t>(start)].cell)};
    for (const Step& one : found.trail) {
        const Point centre = grid().centre(nodes_[static_cast<std::size_t>(one.node)].cell);
        if (one.node != start) points.push_back(centre);
        if (one.exit == CROSSING) continue;
        const Point step = steps[static_cast<std::size_t>(one.exit)];
        points.push_back({centre.x + step.x / 2, centre.y + step.y / 2});
    }
    points.push_back(grid().centre(nodes_[static_cast<std::size_t>(found.node)].cell));
    return points;
}

WayPtr Network::way_of(const Arrived& found) {
    const int start = found.trail.front().node;
    std::vector<double> speeds;
    for (const Step& one : found.trail) {
        if (one.node != start) speeds.push_back(speed_of(one.node));
        if (one.exit != CROSSING) speeds.push_back(speed_of(one.node));
    }
    speeds.push_back(1.0);
    return std::make_shared<const Way>(points_of(found), std::move(speeds));
}

std::vector<int> Network::arrivals_at(Cell station) const {
    const Cell end = stop(station);
    std::vector<int> found;
    if (built_.shed_at(end) != nullptr) {
        found.push_back(node_of(end));
        return found;
    }
    for (const Cell cell : built_.station_cells(built_.main_station(end).value_or(end)))
        if (const int node = node_of(cell); node >= 0) found.push_back(node);
    return found;
}

WayPtr Network::route(Cell start, Cell end, Runs runs) {
    renew();
    const auto [kept, fresh] = routes_.try_emplace(key(grid().flat(start), grid().flat(end), runs));
    if (fresh) {
        const auto found = reach(node_of(stop(start)), NOWHERE, arrivals_at(end), runs);
        if (found) kept->second = way_of(*found);
    }
    return kept->second;
}

std::optional<double> Network::route_length(Cell start, Cell end, Runs runs) {
    renew();
    const std::uint64_t asked = key(grid().flat(start), grid().flat(end), runs);
    const auto [kept, fresh] = route_lengths_.try_emplace(asked);
    if (fresh) {
        std::vector<Point> points;
        const auto route = routes_.find(asked);
        if (route != routes_.end()) {
            if (route->second) points = route->second->points;
        } else if (const auto found = reach(node_of(stop(start)), NOWHERE, arrivals_at(end), runs)) {
            points = points_of(*found);
        }
        if (!points.empty()) {
            Sum length;
            for (std::size_t k = 1; k < points.size(); ++k) length += distance(points[k - 1], points[k]);
            kept->second = length;
        }
    }
    return kept->second;
}

double Network::path_fuel_length(const Way& way) {
    renew();
    Sum burnt;
    for (std::size_t k = 1; k < way.points.size(); ++k) {
        const Point a = way.points[k - 1], b = way.points[k];
        burnt += distance(a, b) * burn_of(cell_at(middle_of(a, b)));
    }
    return burnt;
}

std::optional<double> Network::fuel_length(Cell start, Cell end, Runs runs) {
    const WayPtr way = route(start, end, runs);
    if (!way) return std::nullopt;
    const auto [kept, fresh] = fuel_lengths_.try_emplace(key(grid().flat(start), grid().flat(end), runs));
    if (fresh) kept->second = path_fuel_length(*way);
    return kept->second;
}

WayPtr Network::way_on(Cell cell, int entry, Cell arrival, Runs runs) {
    renew();
    const int target = node_of(stop(arrival));
    if (target < 0) return nullptr;
    const auto found = reach(node_of(cell), entry, {target}, runs);
    return found ? way_of(*found) : nullptr;
}

std::vector<Network::Found> Network::ways_avoiding(Cell cell, int entry, const std::vector<Cell>& arrivals,
                                                   const Extra& extra, Runs runs, double most) {
    renew();
    std::vector<Found> found;
    const int start = node_of(cell);
    if (start < 0) return found;
    std::vector<int> targets;
    for (const Cell one : arrivals) targets.push_back(node_of(stop(one)));
    const auto among = [](const std::vector<int>& nodes, int node) {
        return std::find(nodes.begin(), nodes.end(), node) != nodes.end();
    };
    std::vector<int> there;
    std::vector<Step> taken;
    std::vector<Open> open = {{0.0, 0, start, entry, -1}};
    std::vector<std::uint16_t> seen(nodes_.size());
    int count = 1;
    const auto push = [&](double cost, int node, int into, int before, int from, int exit) {
        taken.push_back({before, from, exit});
        open.push_back({cost, count++, node, into, static_cast<int>(taken.size()) - 1});
        std::push_heap(open.begin(), open.end());
    };
    while (!open.empty() && found.size() < arrivals.size()) {
        std::pop_heap(open.begin(), open.end());
        const Open now = open.back();
        open.pop_back();
        if (now.cost > most) break;
        const Node& here = nodes_[static_cast<std::size_t>(now.node)];
        const bool arrival = among(targets, now.node);
        if (arrival && now.last >= 0 && !among(there, now.node)) {
            there.push_back(now.node);
            const auto which = static_cast<std::size_t>(std::find(targets.begin(), targets.end(), now.node) - targets.begin());
            found.push_back({arrivals[which], now.cost, way_of({trail_of(taken, now.last), now.node})});
        }
        const auto bit = static_cast<std::uint16_t>(1u << (now.entry + 1));
        std::uint16_t& entries = seen[static_cast<std::size_t>(now.node)];
        if (entries & bit) continue;
        entries |= bit;
        if (now.last >= 0 && here.shed) continue;
        for (const int beside : here.beside) push(now.cost + 1.0, beside, NOWHERE, now.last, now.node, CROSSING);
        each_exit(here, now.entry, runs, [&](int exit) {
            const Exit beyond = grid().track_exit(here.cell, exit);
            const int next = node_of(beyond.cell);
            if (!joins(next, beyond.point)) return;
            double step = lengths_[static_cast<std::size_t>(exit)];
            if (now.entry != NOWHERE && !arrival) step += extra(here.cell, now.entry, exit);
            push(now.cost + step, next, beyond.point, now.last, now.node, exit);
        });
    }
    return found;
}

int Network::entry_point(Cell cell, Point point) const {
    const Point centre = grid().centre(cell);
    const auto& steps = grid().track_steps();
    int nearest = 0;
    double least = std::numeric_limits<double>::infinity();
    for (std::size_t k = 0; k < steps.size(); ++k) {
        const double gap = std::hypot(centre.x + steps[k].x / 2 - point.x, centre.y + steps[k].y / 2 - point.y);
        if (gap < least) {
            least = gap;
            nearest = static_cast<int>(k);
        }
    }
    return nearest;
}

double Network::speed_in(Cell cell) {
    renew();
    const int node = node_of(cell);
    return node < 0 ? 1.0 : speed_of(node);
}

// By the track's bed, track under a flyover keeping its own, and no faster than up a ramp beside one.
double Network::speed_of(int place) {
    Node& node = nodes_[static_cast<std::size_t>(place)];
    if (node.speed >= 0) return node.speed;
    const std::vector<Track> pieces = built_.track_at(node.cell);
    if (pieces.empty()) return node.speed = 1.0;
    const Ground ground = land_.ground(node.cell);
    double ground_speed = std::numeric_limits<double>::infinity(), over_speed = ground_speed;
    bool ramp = false;
    for (const Track& piece : pieces) {
        double& speed = built_.is_flyover(piece) ? over_speed : ground_speed;
        speed = std::min(speed, track_rules_for(ground, piece.bed, piece.bridge).speed_factor);
        for (const int point : piece.ends) {
            const Exit beyond = grid().track_exit(node.cell, point);
            if (!grid().contains(beyond.cell)) continue;
            for (const Track& other : built_.track_at(beyond.cell))
                ramp = ramp || (other.ends_at(beyond.point) && built_.is_flyover(other));
        }
    }
    double speed = std::isinf(ground_speed) ? over_speed : ground_speed;
    if (ramp) speed = std::min(speed, ramp_rules().speed_factor);
    return node.speed = std::max(0.2, speed);
}

double Network::burn_of(Cell cell) {
    const int place = node_of(cell);
    if (place < 0) return 1.0;
    Node& node = nodes_[static_cast<std::size_t>(place)];
    if (node.burn >= 0) return node.burn;
    const std::vector<Track> pieces = built_.track_at(cell);
    if (pieces.empty()) return node.burn = 1.0;
    return node.burn = track_rules_for(land_.ground(cell), pieces[0].bed, pieces[0].bridge).burn_factor;
}

bool Network::leads(Cell cell, int entry, int exit, Runs runs) {
    renew();
    const int node = node_of(cell);
    if (node < 0) return false;
    bool found = false;
    each_exit(nodes_[static_cast<std::size_t>(node)], entry, runs, [&](int one) { found = found || one == exit; });
    return found;
}

bool Network::in_stop(Point point) {
    renew();
    const int node = node_of(cell_at(point));
    return node >= 0 && nodes_[static_cast<std::size_t>(node)].stop;
}

const std::set<Cell>& Network::connected() {
    renew();
    if (!connected_) {
        std::set<Cell> joined;
        for (const Cell station : built_.stations())
            if (leads_elsewhere(station)) joined.insert(known_as(station));
        connected_ = std::move(joined);
    }
    return *connected_;
}

// Whether track leads from a station to another one: along rails or along a guideway, never from
// one onto the other, as no train runs on both.
bool Network::leads_elsewhere(Cell station) const {
    for (const bool maglev : {false, true}) {
        std::vector<std::pair<int, int>> open;
        std::vector<std::uint16_t> seen(nodes_.size());
        for (const Cell cell : built_.station_cells(station))
            if (const int node = node_of(cell); node >= 0) open.emplace_back(node, NOWHERE);
        while (!open.empty()) {
            const auto [node, entry] = open.back();
            open.pop_back();
            const Node& here = nodes_[static_cast<std::size_t>(node)];
            bool found = false;
            each_exit(here, entry, {false, maglev}, [&](int exit) {
                const Exit beyond = grid().track_exit(here.cell, exit);
                const int next = node_of(beyond.cell);
                if (!joins(next, beyond.point)) return;
                const auto main = built_.main_station(beyond.cell);
                if (main && *main != station) found = true;
                std::uint16_t& entries = seen[static_cast<std::size_t>(next)];
                const auto bit = static_cast<std::uint16_t>(1u << (beyond.point + 1));
                if (entries & bit) return;
                entries |= bit;
                open.emplace_back(next, beyond.point);
            });
            if (found) return true;
        }
    }
    return false;
}

}  // namespace rail
