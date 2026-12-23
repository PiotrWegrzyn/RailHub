#include "shown.hpp"

#include <algorithm>
#include <cmath>
#include <set>

#include "../sums.hpp"
#include "../tables.hpp"
#include "../words.hpp"
#include "looks.hpp"
#include "trains.hpp"

namespace rail {

namespace {

// How far a signal stands to the right of the outermost track, before the edge its block begins at, and
// both on the bracket it stands on off the side of a bridge or a guideway, from the track's middle, and
// past the mouth of a tunnel, in metres.
constexpr double ASIDE = 3.9, BEFORE = 9.5;
constexpr double BRIDGE_ASIDE = 3.7, GUIDEWAY_ASIDE = 2.46, BRIDGE_BEFORE = 2.7;
constexpr double PAST_PORTAL = 2.1;
// Signals nearer each other than this, for trains going the same way, are one.
constexpr double SHARED = 3.0;
// How far from the middle of the track a train is still pointed at.
constexpr double WIDE = 1.6;

double coupling() {
    static const double found = table("windows", "TRAIN_COUPLING").real();
    return found;
}

// Whether a car runs in the look of the engine ahead of it, as those of high-speed trains do.
bool in_its_look(const Engine& engine, const std::string& look, const Car& car, int generation) {
    if (!car.dining && car.good != Good::PASSENGERS && car.good != Good::MAIL) return false;
    if (engine.maglev()) return true;
    const List& looks = table("windows", "COACHES").list();
    return generation >= table("windows", "COACHES_FROM").integer() &&
           std::any_of(looks.begin(), looks.end(), [&](const Value& one) { return one.text() == look; });
}

}  // namespace

Shown::Shown(Trains& trains)
    : trains_(trains), rails_(trains.built(), trains.game().land, false),
      guideways_(trains.built(), trains.game().land, true) {}

void Shown::forget(const Train& train) {
    rails_.forget(train);
    guideways_.forget(train);
    bodies_.erase(&train);
    heard_.erase(&train);
    std::erase_if(seen_, [&](const Seen& one) { return one.train == &train; });
}

void Shown::enter(Api& api) {
    api.question("trains_drawn", [this](const Args& args) { return drawn(args); });
    api.question("train_looks", [this](const Args& args) { return looks_from(args.integer("from", 0)); });
    api.question("train_at", [this](const Args& args) { return under(args); });
    api.question("train_place", [this](const Args& args) -> Value {
        const Train* train = trains_.named(args.text("train"));
        const auto found = train != nullptr ? trains_.spot(*train) : std::nullopt;
        if (!found) return {};
        return List{found->at.x * CELL_METRES, found->at.y * CELL_METRES};
    });
    api.question("train_sounds", [this](const Args&) { return sounds(); });
    api.question("signals", [this](const Args&) -> Value {
        Floats found;
        Ints guided;
        for (const Mast& one : masts()) {
            for (const double part : {one.x, one.y, one.up, one.way_x, one.way_y}) found.push_back(static_cast<float>(part));
            guided.push_back(one.guided ? 1 : 0);
        }
        return Dict{{"masts", found}, {"guided", guided}};
    });
    api.question("signals_clear", [this](const Args&) { return clear(); });
    api.question("note_riding", [this](const Args&) { return ridden(); });
}

int Shown::look(const std::string& key, Dict about) {
    const auto [it, made] = known_.try_emplace(key, static_cast<int>(looks_.size()));
    if (made) looks_.push_back(std::move(about));
    return it->second;
}

// The looks from a number on, those of trains yet to be seen too, so that none has to be made ready in
// the middle of a run.
Value Shown::looks_from(int first) {
    for (const auto& train : trains_.all()) body(*train);
    List found;
    for (std::size_t i = static_cast<std::size_t>(std::max(first, 0)); i < looks_.size(); ++i) found.push_back(looks_[i]);
    return found;
}

// A train's parts from its front back, worked out again only once it has another engine or its cars
// change, load or empty.
const Shown::Body& Shown::body(const Train& train) {
    const Engine& engine = *train.engine;
    std::vector<long> made_of = {engine.id};
    for (const Car& car : train.cars())
        made_of.push_back(static_cast<long>(car.good) * 1000 + car.built_as(engine) * 10 + (car.load > 0 ? 2 : 0) + (car.dining ? 1 : 0));
    Body& body = bodies_[&train];
    if (body.made_of == made_of) return body;
    body = {std::move(made_of), {}, {}};
    double back = 0.0;
    const auto add = [&](int look, double length, bool backwards = false) {
        body.parts.push_back({look, back + length / 2, length / 2, backwards});
        body.places.emplace_back(back + length / 2, length / 2);
        back += length + coupling();
    };
    const int worn = look_of(engine, train.name);
    const std::string name = engine.name + (worn == 0 ? "" : "_" + looks_of(engine)[static_cast<std::size_t>(worn - 1)]);
    const Value& made = table("windows", "TRAIN_PARTS").dict().at(engine.name);
    const Value& chimney = made.dict().at("chimney");
    const auto part = [&](const Value& one, int index) {
        const std::string& kind = one.list()[0].text();
        const double length = one.list()[1].real();
        Dict about = {{"part", kind}, {"engine", engine.name}, {"look", name}, {"title", engine.title},
                      {"index", index}, {"length", length}};
        if (index == 0) about.set("chimney", chimney);
        add(look(kind + "/" + name + "/" + std::to_string(index), std::move(about)), length, kind == "tail");
    };
    const List& parts = made.dict().at("parts").list();
    int index = 0;
    for (const Value& one : parts)
        if (one.list()[0].text() != "tail") part(one, index++);
    const std::vector<Car>& cars = train.cars();
    const std::size_t first = static_cast<std::size_t>(engine.own_cars);
    for (std::size_t k = first; k < cars.size(); ++k) {
        const Car& car = cars[k];
        const int generation = car.built_as(engine);
        const bool coach = in_its_look(engine, name, car, generation);
        const char* place = k == first ? "first" : k + 1 == cars.size() ? "last" : "middle";
        const Good good = car.dining ? Good::PASSENGERS : car.good;
        const double length = car_length(good, generation, engine.maglev()) * CELL_METRES - coupling();
        const std::string shown = car.dining ? "dining" : std::string(name_of(car.good));
        const std::string key = "car/" + shown + "/" + std::to_string(generation) + (coach ? "/" + name + "/" + place : "");
        const auto car_look = [&](bool full) {
            Dict about = {{"part", "car"}, {"good", shown}, {"generation", generation}, {"full", full}, {"length", length}};
            if (coach) {
                about.set("engine", engine.name);
                about.set("look", name);
                about.set("place", place);
            }
            return look(key + (full ? "/full" : "/empty"), std::move(about));
        };
        const int empty = car_look(false), full = car_look(true);
        add(car.load > 0 ? full : empty, length);
    }
    for (const Value& one : parts)
        if (one.list()[0].text() == "tail") part(one, index++);
    return body;
}

// For each look the parts of trains out on the track that show in a part of the map, which the camera may
// see turned, each as the twelve numbers of a multimesh's transform; `middles` says how far ahead of its own
// origin a look's model has its middle, and `turned_round` whether that of the last car of a unit is built facing back. And
// of each engine under steam how it stands and how far it has run,
// for its smoke.
Value Shown::drawn(const Args& args) {
    const double left = args.real("x"), top = args.real("y");
    const double right = left + args.real("width"), bottom = top + args.real("height");
    const double turned = args.real("turned", 0.0), cosine = std::cos(turned), sine = std::sin(turned);
    const auto shows = [&](double x, double y, double room) {
        const double along = x * cosine + y * sine, across = y * cosine - x * sine;
        return along >= left - room && along <= right + room && across >= top - room && across <= bottom + room;
    };
    const Value* middles = args.find("middles");
    const Floats ahead_by = middles != nullptr ? middles->floats() : Floats{};
    const Value* turned_round = args.find("turned_round");
    const Ints built_so = turned_round != nullptr ? turned_round->ints() : Ints{};
    const Constructions& built = trains_.built();
    std::vector<Floats> places(looks_.size());
    Ints engines;
    Floats fronts;
    seen_.clear();
    std::vector<Riding::Stand> stands;
    for (const auto& train : trains_.all()) {
        if (!train->path || train->shed == Shed::INSIDE) continue;
        const auto front = trains_.spot(*train);
        if (!front) continue;
        if (!shows(front->at.x * CELL_METRES, front->at.y * CELL_METRES, (train->length() + 2) * CELL_METRES)) continue;
        const Body& made = body(*train);
        places.resize(looks_.size());
        const bool guided = train->engine->maglev();
        (guided ? guideways_ : rails_).stand(*train, trains_.signals(guided).blocks(), made.places, stands);
        for (std::size_t k = 0; k < stands.size(); ++k) {
            const Riding::Place &a = stands[k].ahead, &b = stands[k].behind;
            const double x = (a.x + b.x) / 2, y = (a.y + b.y) / 2, up = (a.up + b.up) / 2, half = made.parts[k].half;
            if (!stands[k].out || stands[k].under) continue;
            if (!shows(x, y, half)) continue;
            if (train->shed != Shed::NONE &&
                built.shed_at(trains_.network().grid().cell_at(x / CELL_METRES, y / CELL_METRES)) != nullptr)
                continue;
            const double dx = a.x - b.x, dy = a.y - b.y, du = a.up - b.up;
            const double flat = std::hypot(dx, dy), far = std::hypot(flat, du);
            if (flat < 1e-6) continue;
            // Along, up from the rails and to the right; the engine at a unit's back runs backwards.
            const std::size_t look = static_cast<std::size_t>(made.parts[k].look);
            const double facing = made.parts[k].backwards && !(look < built_so.size() && built_so[look] != 0) ? -1.0 : 1.0;
            const double ax = facing * dx / far, au = facing * du / far, ay = facing * dy / far;
            const double sx = facing * -dy / flat, sy = facing * dx / flat;
            const double ux = -au * sy, uu = ax * sy - ay * sx, uy = au * sx;
            const double off = look < ahead_by.size() ? static_cast<double>(ahead_by[look]) : 0.0;
            const double ox = x - ax * off, ou = up - au * off, oy = y - ay * off;
            for (const double part : {ax, ux, sx, ox, au, uu, 0.0, ou, ay, uy, sy, oy}) places[look].push_back(static_cast<float>(part));
            seen_.push_back({train.get(), x, y, dx / flat, dy / flat, half});
            if (k == 0) {
                engines.push_back(static_cast<int>(look));
                for (const double part : {x, up, y, ax, au, ay, train->along * CELL_METRES}) fronts.push_back(static_cast<float>(part));
            }
        }
    }
    Ints shown;
    List at;
    for (std::size_t look = 0; look < places.size(); ++look) {
        if (places[look].empty()) continue;
        shown.push_back(static_cast<int>(look));
        at.push_back(std::move(places[look]));
    }
    return Dict{{"known", static_cast<int>(looks_.size())}, {"looks", shown}, {"at", at}, {"engines", engines}, {"fronts", fronts}};
}

// Where every part of every train out on the track stands on the rails, for tools/godot/ride_apart.py.
Value Shown::ridden() {
    Dict found;
    std::vector<Riding::Stand> stands;
    for (const auto& train : trains_.all()) {
        if (!train->path || train->shed == Shed::INSIDE || !trains_.spot(*train)) continue;
        const bool guided = train->engine->maglev();
        (guided ? guideways_ : rails_).stand(*train, trains_.signals(guided).blocks(), body(*train).places, stands);
        List parts;
        for (const Riding::Stand& one : stands)
            parts.push_back(List{one.ahead.x, one.ahead.y, one.behind.x, one.behind.y, one.out});
        found.set(train->name, std::move(parts));
    }
    return found;
}

// What was heard of the trains since this was last asked, and where: the whistle of one setting off, and
// coins for one paid where it stopped.
Value Shown::sounds() {
    List found;
    const auto sound = [&](const char* name, const Point& at) {
        found.push_back(Dict{{"sound", name}, {"x", at.x * CELL_METRES}, {"y", at.y * CELL_METRES}});
    };
    for (const auto& train : trains_.all()) {
        const Heard now = {train->path != nullptr, train->arrivals, sum_of(train->cars(), [](const Car& car) { return car.load; })};
        const auto [it, first] = heard_.try_emplace(train.get(), now);
        const Heard before = std::exchange(it->second, now);
        if (first) continue;
        const bool arrived = now.arrivals != before.arrivals;
        if (arrived && now.load < before.load && train->came_by) sound("clink", train->came_by->points.back());
        if (now.moving && (arrived || !before.moving) && train->shed == Shed::NONE) sound("whistle", train->path->points.front());
    }
    return found;
}

// The train nearest a place, in metres, at most `slack` past its side; null for none.
Value Shown::under(const Args& args) const {
    const double x = args.real("x"), y = args.real("y"), slack = args.real("slack", 0.0);
    const Train* found = nullptr;
    double least = WIDE + slack;
    for (const Seen& one : seen_) {
        const double dx = x - one.x, dy = y - one.y;
        const double along = std::max(std::abs(dx * one.way_x + dy * one.way_y) - one.half, 0.0);
        const double off = std::hypot(along, dx * one.way_y - dy * one.way_x);
        if (off <= least) {
            least = off;
            found = one.train;
        }
    }
    return found != nullptr ? Value(found->name) : Value();
}

const std::vector<Shown::Mast>& Shown::masts() {
    const Constructions& built = trains_.built();
    if (masts_for_ == built.railway_version()) return masts_;
    masts_for_ = built.railway_version();
    masts_.clear();
    const Grid& grid = trains_.network().grid();
    for (const bool guided : {false, true}) {
        Riding& riding = guided ? guideways_ : rails_;
        for (const SignalSpot& spot : trains_.signals(guided).blocks().spots()) {
            const Point at = spot.at.point(), middle = grid.centre(spot.cell);
            const double far = std::hypot(spot.heading.x, spot.heading.y);
            const Point way = {spot.heading.x / far, spot.heading.y / far};
            int point = 0;
            double least = 1e9;
            for (int i = 0; i < grid.track_point_count(); ++i) {
                const Point step = grid.track_steps()[static_cast<std::size_t>(i)];
                const double gap = std::hypot(middle.x + step.x / 2 - at.x, middle.y + step.y / 2 - at.y);
                if (gap < least) {
                    least = gap;
                    point = i;
                }
            }
            const Exit before = grid.track_exit(spot.cell, point);
            const auto here = riding.edge(before.cell, before.point), next = riding.edge(spot.cell, point);
            if (here && next && here->under && next->under) continue;
            const double right = next ? next->right : here ? here->right : 0.0;
            const double up = std::max(here ? here->up : 0.0, next ? next->up : 0.0);
            const double aside = right + (guided ? GUIDEWAY_ASIDE : up > 0 ? BRIDGE_ASIDE : ASIDE);
            const double back = here && here->under ? -PAST_PORTAL : up > 0 ? BRIDGE_BEFORE : BEFORE;
            const double x = at.x * CELL_METRES - way.x * back - way.y * aside;
            const double y = at.y * CELL_METRES - way.y * back + way.x * aside;
            const auto beside = std::find_if(masts_.begin(), masts_.end(), [&](const Mast& one) {
                return one.guided == guided && std::hypot(one.x - x, one.y - y) < SHARED && one.way_x * way.x + one.way_y * way.y > 0.8;
            });
            if (beside == masts_.end())
                masts_.push_back({x, y, up, way.x, way.y, guided, {{grid.flat(spot.cell), spot.at}}});
            else
                beside->guards.emplace_back(grid.flat(spot.cell), spot.at);
        }
    }
    return masts_;
}

// Whether each signal shows clear: the way past it is set for a train, or no train holds its block.
Value Shown::clear() {
    std::set<std::tuple<bool, int, Mark>> set, held;
    for (const auto& train : trains_.all())
        for (const Claim& claim : train->claims)
            if (!claim.soft && claim.pass.start > train->along)
                set.insert({train->engine->maglev(), claim.pass.cell, claim.pass.entry});
    const Grid& grid = trains_.network().grid();
    for (const bool guided : {false, true})
        for (const SignalSpot* spot : trains_.signals(guided).blocks().occupied(trains_.all()))
            held.insert({guided, grid.flat(spot->cell), spot->at});
    Ints found;
    for (const Mast& one : masts()) {
        const bool set_past = std::any_of(one.guards.begin(), one.guards.end(), [&](const auto& block) {
            return set.count({one.guided, block.first, block.second}) > 0;
        });
        const bool taken = std::any_of(one.guards.begin(), one.guards.end(), [&](const auto& block) {
            return held.count({one.guided, block.first, block.second}) > 0;
        });
        found.push_back(set_past || !taken ? 1 : 0);
    }
    return found;
}

}  // namespace rail
