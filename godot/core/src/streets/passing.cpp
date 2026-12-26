#include "passing.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>

#include "../tables.hpp"
#include "noise.hpp"
#include "things.hpp"

namespace rail::streets {

namespace {

using BySurface = std::array<double, SURFACES>;

struct Rules {
    Rules() {
        const Value& read = table("streets", "kerbside");
        const auto number = [&](const char* name) { return read[name].real(); };
        const auto by_surface = [&](const char* name) {
            BySurface found{};
            for (const auto& [surface, value] : read[name].dict())
                found[static_cast<std::size_t>(std::stoi(surface))] = value.real();
            return found;
        };
        const auto numbers = [&](const char* name) {
            std::vector<double> found;
            for (const Value& one : read[name].list()) found.push_back(one.real());
            return found;
        };
        driven = by_surface("DRIVEN");
        waited = by_surface("WAITED");
        walked = by_surface("WALKED");
        lane = by_surface("LANE");
        path = by_surface("PATH");
        kerb = number("KERB") - number("GAP");
        lamp_out = number("LAMP_OUT");
        clear = number("CLEAR");
        apart = number("APART");
        spots = numbers("SPOTS");
        strays = number("STRAYS");
        mix = numbers("APART_MIX");
        chance = number("MIX_CHANCE");
        short_of = number("STOPS_SHORT");
        gap = number("QUEUE_GAP");
        behind_posts = number("BEHIND_POSTS");
        corner = number("CORNER");
        queued = numbers("QUEUED");
        metres = table("streets", "lit_scene")["CELL_METRES"].real();
    }

    // The shares of the roads something drives along, of the rooms at their kerbs and of the spots on foot that are taken.
    BySurface driven, waited, walked;
    // How far from the middle of a road things drive, people walk, what waits has its outer side and lamps stand.
    BySurface lane, path;
    double kerb, lamp_out;
    double clear;  // how far from where roads meet everything keeps
    double apart;  // how far past its own length what drives keeps from what waits
    // Where along a road people walk, as shares of its length, and how far either way of there.
    std::vector<double> spots;
    double strays;
    // How far apart the picks of roads side by side lie, across the map and down it, and those along one road, and how
    // much of each is left to chance.
    std::vector<double> mix;
    double chance;
    // How far short of a closed road the first in the queue stops, how far apart those behind it stand, how far
    // behind the posts people do, how far from where roads meet the last of them keeps, and how likely each is there.
    double short_of, gap, behind_posts, corner;
    std::vector<double> queued;
    double metres;  // to a cell; all the others are in metres too
};

const Rules& rules() {
    static const Rules found;
    return found;
}

double of(const BySurface& shares, Surface surface) { return shares[static_cast<std::size_t>(surface)]; }

// How near a closed stretch of road and a queue before it anything else may stand, and how likely people wait on
// foot on the right of the road and on its left.
constexpr double FROM_CLOSED = 0.6, FROM_QUEUE = 0.3;
constexpr std::array<std::pair<double, double>, 2> ON_FOOT = {{{1.0, 0.55}, {-1.0, 0.35}}};
constexpr double BESIDE_POSTS = 0.5;
// The way a lamp with no arm is turned.
constexpr double ARMLESS = 30.0;

// The numbers added up as numpy adds them, eight sums side by side.
double added(const std::vector<double>& all) {
    if (all.size() < 8) {
        double sum = 0.0;
        for (const double one : all) sum += one;
        return sum;
    }
    std::array<double, 8> sums{};
    const std::size_t whole = all.size() - all.size() % 8;
    for (std::size_t i = 0; i < whole; ++i) sums[i % 8] += all[i];
    double sum = ((sums[0] + sums[1]) + (sums[2] + sums[3])) + ((sums[4] + sums[5]) + (sums[6] + sums[7]));
    for (std::size_t i = whole; i < all.size(); ++i) sum += all[i];
    return sum;
}

}  // namespace

// A road being filled: what already goes along it, and which way it runs.
class Traffic::Filled {
public:
    explicit Filled(const Road& road) : surface(road.surface), closed(road.closed) {
        const Point a = road.lies ? (*road.lies)[0] : Hexes::point(road.from);
        const Point b = road.lies ? (*road.lies)[1] : Hexes::point(road.to);
        const double length = std::hypot(b.x - a.x, b.y - a.y);
        start_ = a;
        way_ = {(b.x - a.x) / length, (b.y - a.y) / length};
        runs = std::atan2(way_.y, way_.x) * 180 / std::numbers::pi;
        long_ = length * rules().metres;
        seed_ = road.from.x * 31 + road.from.y * 17 + road.to.x * 13 + road.to.y * 7;
        middle_ = {road.from.x + road.to.x, road.from.y + road.to.y};
    }

    double length() const { return long_; }
    // The way something on the right of the road drives, or on its left.
    double way_on(bool right) const { return right ? runs : runs + 180; }
    // A number from 0 to 1 by chance for a spot along it.
    double roll(int spot, int salt) const { return table_hash(seed_, spot, salt); }
    // And one far from those of the roads near it, so that they look unlike.
    double mix(int spot, int salt) const {
        const std::vector<double>& by = rules().mix;
        const double step = by[0] * middle_.x + by[1] * middle_.y + by[2] * (spot + salt * 7);
        return std::fmod(step + rules().chance * roll(spot, salt), 1.0);
    }

    // Whether a look is not along the road yet: nothing comes twice along one.
    bool once(int model) {
        if (std::ranges::find(looks_, model) != looks_.end()) return false;
        looks_.push_back(model);
        return true;
    }
    // Puts something so far along it and to its right, in metres, `reach` long either way.
    void put(int model, double along, double aside, double way, double reach) {
        const double far = along / rules().metres, out = aside / rules().metres;
        placed_.push_back({{model,
                            {start_.x + way_.x * far - way_.y * out, start_.y + way_.y * far + way_.x * out},
                            std::fmod(way + 720, 360),
                            reach / rules().metres},
                           along, reach});
    }
    // What is there so far is the queue before the closed stretch: nothing that comes after stays where that or the
    // stretch itself is.
    void queue_ends() { queue_ = placed_.size(); }
    std::vector<Passing> taken() const {
        std::vector<Passing> found;
        std::array<double, 2> ahead{};  // how far out from the middle a queue reaches on each side
        const auto side_of = [this](const Placed& one) { return one.along - long_ / 2 > 0 ? 1u : 0u; };
        const auto away = [this](const Placed& one) { return std::abs(one.along - long_ / 2); };
        for (std::size_t i = 0; i < queue_; ++i) {
            double& far = ahead[side_of(placed_[i])];
            far = std::max(far, away(placed_[i]) + placed_[i].reach);
        }
        for (std::size_t i = 0; i < placed_.size(); ++i) {
            const Placed& one = placed_[i];
            const bool gone = i >= queue_ && closed > 0 &&
                              away(one) - one.reach <= std::max(closed + FROM_CLOSED, ahead[side_of(one)] + FROM_QUEUE);
            if (!gone) found.push_back(one.passing);
        }
        return found;
    }

    Surface surface;
    double closed;
    double runs;  // the way from its first corner to its second, in degrees
    // Where something drives along it, how far that reaches and on which side: 1 on the right, -1 on the left.
    double driven = 0.0, driven_reach = 0.0;
    int driven_side = 0;

private:
    struct Placed {
        Passing passing;
        double along = 0.0, reach = 0.0;  // in metres
    };

    Point start_, way_;
    double long_ = 0.0;
    std::int64_t seed_ = 0;
    Hexes::Key middle_;
    std::vector<int> looks_;
    std::vector<Placed> placed_;
    std::size_t queue_ = 0;
};

Traffic::Traffic(int age) : age_(age) {
    const Value& read = table("streets", "kerbside");
    room_ = read["ROOMS"][std::to_string(age)].real();
    const Value& lamp = read["LAMPS"][std::to_string(age)];
    armed_ = static_cast<bool>(lamp);
    lamp_ = things().lamps.at(armed_ ? lamp.text() : "gas");
    driving_ = roster(read["DRIVING"]);
    waiting_ = roster(read["WAITING"]);
    walking_ = roster(read["WALKING"]);
    queueing_ = roster(read["QUEUEING"]);
}

Traffic::Roster Traffic::roster(const Value& who) const {
    Roster found;
    std::array<std::vector<double>, SURFACES> often;
    for (const Value& one : who.list()) {
        if (age_ < one["ages"][0].integer() || age_ > one["ages"][1].integer()) continue;
        const Passer& passer = things().passers.find(one["kind"].text())->second;
        for (const Value& road : one["roads"].list()) {
            const auto surface = static_cast<std::size_t>(road.integer());
            found[surface].push_back({passer.model, passer.looks, passer.ahead, passer.aside, 0.0});
            often[surface].push_back(one["often"].real());
        }
    }
    for (std::size_t surface = 0; surface < found.size(); ++surface) {
        const double all = added(often[surface]);
        double so_far = 0.0;
        for (std::size_t i = 0; i < found[surface].size(); ++i) {
            so_far += often[surface][i];
            found[surface][i].until = i + 1 < found[surface].size() ? so_far / all : 1.0;
        }
    }
    return found;
}

// What comes along a road at a spot, of who comes along roads like it.
std::optional<Traffic::Picked> Traffic::pick(const Roster& roster, const Filled& road, int spot, int salt) {
    const std::vector<Comes>& coming = roster[static_cast<std::size_t>(road.surface)];
    if (coming.empty()) return std::nullopt;
    const double roll = road.mix(spot, salt);
    const auto one = std::ranges::upper_bound(coming, roll, {}, &Comes::until);
    const double first = one == coming.begin() ? 0.0 : std::prev(one)->until;
    // Its look goes by where in its share the pick fell, so it is as far from those near it.
    const double share = (roll - first) / (one->until - first);
    const int look = std::min(static_cast<int>(share * one->looks), one->looks - 1);
    return Picked{one->model + look, one->ahead, one->aside};
}

std::vector<Passing> Traffic::along(const Road& road) const {
    Filled filled(road);
    if (road.closed > 0) queue(filled);
    filled.queue_ends();
    drive(filled);
    wait(filled);
    walk(filled);
    light(filled);
    return filled.taken();
}

// What waits before a road closed for a train, on both sides of the track: one behind another in the lane that
// comes to it, and people on foot beside them.
void Traffic::queue(Filled& road) const {
    const double half = road.length() / 2;
    for (int number = 0; number < 2; ++number) {
        const double side = number == 0 ? 1.0 : -1.0;
        const bool right = number == 1;
        const double lane = of(rules().lane, road.surface) * (right ? 1.0 : -1.0);
        double front = road.closed + rules().short_of;
        for (std::size_t turn = 0; turn < rules().queued.size(); ++turn) {
            const int spot = 41 + number * 4 + static_cast<int>(turn);
            // Nobody stands behind a gap in the queue.
            if (road.roll(spot, 703) >= rules().queued[turn]) break;
            const auto one = pick(queueing_, road, spot, 642);
            if (!one || 2 * one->ahead > half - rules().corner - front || !road.once(one->model)) break;
            road.put(one->model, half + side * (front + one->ahead), lane, road.way_on(right), one->ahead);
            front += 2 * one->ahead + rules().gap;
        }
        for (const auto& [beside, share] : ON_FOOT) {
            const int spot = 61 + number * 2 + (beside > 0 ? 1 : 0);
            if (road.roll(spot, 643) >= share) continue;
            const auto one = pick(walking_, road, spot, 644);
            if (!one || !road.once(one->model)) continue;
            // On the side of the lane coming to the track they keep behind what closes it.
            const double back = beside == (right ? 1.0 : -1.0) ? rules().behind_posts : BESIDE_POSTS;
            const double along = half + side * (road.closed + back + one->ahead);
            road.put(one->model, along, of(rules().path, road.surface) * beside, road.way_on(right), one->ahead);
        }
    }
}

void Traffic::drive(Filled& road) const {
    if (road.roll(0, 601) >= of(rules().driven, road.surface)) return;
    const auto one = pick(driving_, road, 0, 602);
    if (!one) return;
    const bool right = road.roll(0, 604) < 0.5;
    const double keeps = rules().clear + one->ahead;
    if (road.length() < 2 * keeps || !road.once(one->model)) return;
    road.driven = keeps + std::max(road.length() - 2 * keeps, 0.0) * road.roll(0, 605);
    road.driven_reach = one->ahead;
    road.driven_side = right ? 1 : -1;
    road.put(one->model, road.driven, of(rules().lane, road.surface) * road.driven_side, road.way_on(right), one->ahead);
}

// Puts what waits along the kerbs, in rooms either side, where nothing drives past.
void Traffic::wait(Filled& road) const {
    const int count = static_cast<int>(std::floor((road.length() - 2 * rules().clear) / room_));
    const double start = (road.length() - count * room_) / 2;
    for (int room = 0; room < count; ++room)
        for (int number = 0; number < 2; ++number) {
            const int side = number == 0 ? 1 : -1, place = 1 + room * 2 + number;
            if (road.roll(place, 611) >= of(rules().waited, road.surface)) continue;
            const auto one = pick(waiting_, road, place, 612);
            if (!one) continue;
            const double slack = std::max(room_ / 2 - one->ahead - rules().apart / 2, 0.0);
            const double along = start + (room + 0.5) * room_ + slack * (2 * road.roll(place, 614) - 1);
            const double room = one->ahead + road.driven_reach + rules().apart;
            if (road.driven_side == side && std::abs(along - road.driven) <= room) continue;
            if (!road.once(one->model)) continue;
            road.put(one->model, along, (rules().kerb - one->aside) * side, road.way_on(side > 0), one->ahead);
        }
}

// Puts people on foot along both sides of the road, going either way.
void Traffic::walk(Filled& road) const {
    // The way they go is counted from the side of a cell the road runs along, one way or the other.
    const int side = static_cast<int>(std::lround((road.runs - 90) / 60) + 6) % 3;
    for (std::size_t number = 0; number < rules().spots.size(); ++number)
        for (int other = 0; other < 2; ++other) {
            const int place = 101 + static_cast<int>(number) * 2 + other;
            if (road.roll(place, 621) >= of(rules().walked, road.surface)) continue;
            const auto one = pick(walking_, road, place, 622);
            if (!one) continue;
            const double strays = rules().strays * (2 * road.roll(place, 624) - 1);
            const bool back = road.roll(place, 625) < 0.5;
            if (!road.once(one->model)) continue;
            const double along = road.length() * (rules().spots[number] + strays);
            const double aside = of(rules().path, road.surface) * (other == 0 ? 1.0 : -1.0);
            road.put(one->model, along, aside, 90 + 60 * side + (back ? 180 : 0), 0.0);
        }
}

// Puts a lamp on the pavement halfway along a street, its arm over the road.
void Traffic::light(Filled& road) const {
    if (road.surface != STREET && road.surface != ASPHALT) return;
    const bool right = road.roll(0, 631) < 0.5;
    const double across = 60 * std::round((road.runs + (right ? -90 : 90)) / 60);
    road.put(lamp_, road.length() / 2, right ? rules().lamp_out : -rules().lamp_out, armed_ ? across : ARMLESS, 0.0);
}

}  // namespace rail::streets
