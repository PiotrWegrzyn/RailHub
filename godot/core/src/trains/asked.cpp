// What the windows ask of the trains, their schedules and the engines on sale.

#include <algorithm>
#include <cctype>
#include <cmath>
#include <map>

#include "../building/building.hpp"
#include "../money/boards.hpp"
#include "../money/prices.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"
#include "../words.hpp"
#include "looks.hpp"
#include "shown.hpp"
#include "trains.hpp"

namespace rail {

namespace {

double least(const char* what) { return table("windows", what).real(); }

Value goods_of(const Cargo& cargo) {
    return listed(cargo.goods, [](Good good) { return name_of(good); });
}

std::string lower(std::string text) {
    for (char& one : text) one = static_cast<char>(std::tolower(static_cast<unsigned char>(one)));
    return text;
}

// How many cars of each cargo there are, in the order each first comes.
std::vector<std::pair<Cargo, int>> counted(const std::vector<Stop>& stops) {
    std::vector<std::pair<Cargo, int>> found;
    for (const Stop& stop : stops)
        for (const Asked& car : stop.cars) {
            const auto same = std::ranges::find_if(found, [&](const auto& one) { return one.first == car.cargo; });
            if (same != found.end())
                ++same->second;
            else
                found.emplace_back(car.cargo, 1);
        }
    return found;
}

Value carries(const std::vector<std::pair<Cargo, int>>& cars) {
    return listed(cars, [](const auto& one) {
        return Dict{{"goods", goods_of(one.first)}, {"cars", one.second}};
    });
}

std::string gathered(const Calls::Gathered& one) {
    const double held = std::min(std::nearbyint(one.there), std::ceil(one.fills) - 1);
    return name_of(one.good) + " " + with_commas(held) + " of " + with_commas(one.fills);
}

bool no_way(const std::string& status) {
    static const auto STATUSES = table("railway", "NO_WAY_ON").list();
    return std::ranges::any_of(STATUSES, [&](const Value& one) { return one.text() == status; });
}

Value told(const Trains::Spot& spot) {
    return Dict{{"at", List{spot.at.x, spot.at.y}}, {"facing", List{spot.way.x, spot.way.y}}};
}

const Value* flow_of(const List& flows, const std::string& name) {
    for (const Value& one : flows)
        if (one["good"].text() == name) return &one;
    return nullptr;
}

}  // namespace

void Trains::enter(Api& api) {
    enter_questions(api);
    enter_actions(api);
    shown_->enter(api);
}

Train& Trains::train_in(const Args& args) {
    Train* found = named(args.text("train"));
    if (found == nullptr) throw Wrong("There is no train " + args.text("train"));
    return *found;
}

Schedule& Trains::schedule_in(const Args& args) {
    Schedule* found = schedules_.named(args.text("schedule"));
    if (found == nullptr) throw Wrong("There is no schedule " + args.text("schedule"));
    return *found;
}

// ---- in words

std::string Trains::shown(const std::string& status) const {
    static const std::vector<std::string> LEADS = {"Following ", "Waiting at a signal for room behind ", "Waiting at a signal for ",
                                                   "Gave way to break a deadlock with "};
    for (const std::string& lead : LEADS) {
        if (!status.starts_with(lead)) continue;
        std::string found = lead, rest = status.substr(lead.size());
        for (;;) {
            const std::size_t comma = rest.find(", "), both = rest.find(" and ");
            const std::size_t end = std::min(comma, both);
            const std::string name = rest.substr(0, end);
            const Train* train = named(name);
            found += train != nullptr ? title(*train) : name;
            if (end == std::string::npos) return found;
            const std::size_t gap = end == comma ? 2 : 5;
            found += rest.substr(end, gap);
            rest = rest.substr(end + gap);
        }
    }
    return status;
}

std::string Trains::standing(Train& train) {
    const auto waiting = calls_.gathering(train);
    return shown(train.status) + (waiting.empty() ? "" : ": " + gathered(waiting.front().second.front()));
}

std::string Trains::leg_warning(const std::vector<Stop>& stops, std::size_t index, double leg, const Engine& engine) {
    return "From " + stations().name(stops[index].cell) + " to " + stations().name(stops[(index + 1) % stops.size()].cell) + " is " +
           with_commas(leg) + " cells, but it carries fuel for only " + with_commas(engine.tank);
}

std::vector<std::pair<std::size_t, double>> Trains::long_legs(const std::vector<Stop>& stops, const Engine& engine) {
    std::vector<std::pair<std::size_t, double>> found;
    if (engine.tank == 0.0) return found;
    const auto legs = schedules_.leg_lengths(stops, engine);
    for (std::size_t k = 0; k < legs.size(); ++k)
        if (legs[k] && whole(*legs[k]) > engine.tank) found.emplace_back(k, *legs[k]);
    return found;
}

std::string Trains::warning(const Train& train) {
    if (const auto bound = destination(train); bound && no_way(train.status))
        return train.status + ", " + stations().name(*bound) + ": it waits here until track joins them";
    const auto legs = long_legs(train.stops, *train.engine);
    if (legs.empty()) return "";
    return leg_warning(train.stops, legs.front().first, legs.front().second, *train.engine) + ". Add a stop between them to refuel at.";
}

// That no engine on sale could run a schedule, and why the one carrying fuel the furthest couldn't.
std::string Trains::none_on_sale(const Schedule& schedule) {
    std::vector<const Engine*> known = on_sale();
    std::ranges::stable_sort(known, std::greater<>(), [](const Engine* one) { return one->tank; });
    std::string first;
    for (const Engine* one : known) {
        const std::string reason = schedules_.cannot_run(schedule, *one);
        if (reason.empty()) return "";
        if (first.empty()) first = reason;
    }
    return first.empty() ? "" : "No engine on sale could run it: " + first;
}

// ---- trains

List Trains::cars_of(Train& train) {
    const auto waiting = calls_.gathering(train);
    std::vector<char> waited(train.cars().size(), 0), left(train.cars().size(), 0);
    if (!train.stops.empty() && !train.path) calls_.look_over(train, train.leaving(), waited, left);
    List found;
    for (std::size_t k = 0; k < train.cars().size(); ++k) {
        const Car& car = train.cars()[k];
        List gathering;
        for (const auto& [index, goods] : waiting)
            if (index == k)
                for (const auto& one : goods) gathering.push_back(List{name_of(one.good), one.there, one.fills});
        found.push_back(Dict{{"good", car.dining ? "" : name_of(car.good)},
                             {"goods", car.mixed() ? goods_of(car.mix) : Value(List{})},
                             {"load", car.load},
                             {"capacity", car.capacity},
                             {"tonnes", car.tonnes()},
                             {"dining", car.dining},
                             {"gathering", std::move(gathering)},
                             {"waited_for", waited[k] != 0},
                             {"stays", left[k] != 0}});
    }
    return found;
}

Dict Trains::about(Train& train) {
    const auto category = category_of(*train.engine);
    return Dict{{"id", train.name},
                {"title", title(train)},
                {"engine", train.engine->name},
                {"look", look_of(*train.engine, train.name)},
                {"category", category ? lower(name_of(*category)) : ""},
                {"schedule", train.schedule != nullptr ? train.schedule->name : ""},
                {"schedule_title", train.schedule != nullptr ? schedules_.title(*train.schedule) : ""},
                {"cars", cars_of(train)},
                {"tonnes", train.tonnes()},
                {"most_tonnes", train.engine->pull},
                {"resale", resale(*train.engine)}};
}

Value Trains::told_list() {
    List found;
    struct Alike {
        int trains = 0;
        double price = 0.0, least = 0.0;
    };
    std::vector<std::pair<const Engine*, Alike>> newer;
    std::map<const Engine*, std::vector<const Engine*>> swaps;
    for (const auto& one : trains_) {
        Train& train = *one;
        Dict told = about(train);
        const bool running = train.path && !train.stops.empty() && train.away <= 0;
        if (running) {
            const Stop& bound = train.stops[train.bound_index()];
            told.set("doing", "to " + stations().name(bound.cell) + (bound.refuel_only ? " to refuel" : ""));
        } else {
            told.set("doing", standing(train));
        }
        told.set("stuck", !warning(train).empty());
        told.set("last_round", train.last_round ? Value(*train.last_round) : Value());
        std::vector<Cell> calls;
        for (const Stop& stop : train.stops)
            if (std::ranges::find(calls, stop.cell) == calls.end()) calls.push_back(stop.cell);
        told.set("calls_cells", listed(calls, [](Cell cell) { return cell; }));
        Dict upgraded;
        const auto [swap, unknown] = swaps.try_emplace(train.engine);
        if (unknown) swap->second = upgrades(*train.engine);
        for (const Engine* engine : swap->second) {
            const double price = swap_price(train, *engine);
            upgraded.set(engine->name, price);
            auto same = std::ranges::find(newer, engine, [](const auto& each) { return each.first; });
            if (same == newer.end()) same = newer.insert(newer.end(), {engine, {0, 0.0, price}});
            ++same->second.trains;
            same->second.price += price;
            same->second.least = std::min(same->second.least, price);
        }
        told.set("upgrades", std::move(upgraded));
        found.push_back(std::move(told));
    }
    Dict all;
    for (const auto& [engine, alike] : newer)
        all.set(engine->name, Dict{{"trains", alike.trains}, {"price", alike.price}, {"least", alike.least}});
    return Dict{{"trains", std::move(found)}, {"upgrade_all", std::move(all)}};
}

Value Trains::told(Train& train) {
    Dict found = about(train);
    const Schedule* schedule = train.schedule;
    const auto onward = destination(train);
    const std::vector<double> worths = cargo_worth(train);
    List cars = found.at("cars").list();
    for (std::size_t k = 0; k < cars.size(); ++k) cars[k].dict().set("worth", worths[k]);
    found.set("cars", std::move(cars));
    found.set("label", train.label);
    found.set("status", standing(train));
    found.set("warning", warning(train));
    found.set("running", train.path != nullptr);
    found.set("first", train.first);
    found.set("takes_up_later",
              schedule != nullptr && train.away <= 0 && (train.taken_from != schedule || train.taken_version != schedule->version));
    found.set("onward", onward ? stations().name(*onward) : "");
    found.set("speed_share", pull(train));
    found.set("full_speed_share", 1.0 - train.engine->slowdown);
    if (const auto one = ride(train, &worths))
        found.set("ride", Dict{{"cells", one->cells},
                               {"cargo", one->cargo},
                               {"fuel", one->fuel},
                               {"loaded", one->loaded},
                               {"loaded_cars", one->loaded_cars},
                               {"empty", one->empty},
                               {"empty_cars", one->empty_cars},
                               {"net", one->net()}});
    else
        found.set("ride", Value());
    const int era = boards().wagons();
    found.set("upkeep", Dict{{"stations", sum_of(built().stations(), [&](Cell one) { return stations().upkeep(one, era); })},
                             {"track", track_upkeep(network_.built().track(), network_.grid().fine())},
                             {"crews", crew_wages()}});
    int current = -1;
    if (train.away <= 0 && !train.stops.empty()) current = static_cast<int>(train.path ? train.bound_index() : train.leaving_index());
    found.set("current_stop", current);
    List stops;
    for (std::size_t k = 0; k < train.stops.size(); ++k) {
        const Stop& stop = train.stops[k];
        const auto next = static_cast<std::size_t>(train.onward(static_cast<int>(k)));
        stops.push_back(Dict{{"cell", stop.cell},
                             {"name", stations().name(stop.cell)},
                             {"onward", stations().name(train.stops[next].cell)},
                             {"refuel_only", stop.refuel_only},
                             {"cars", carries(counted({stop}))},
                             {"locked", std::ranges::count_if(stop.cars, [](const Asked& car) { return car.wait; })}});
    }
    found.set("stops", std::move(stops));
    return found;
}

// ---- schedules

Value Trains::told_schedules() {
    return listed(schedules_.all(), [&](const auto& one) {
        const std::vector<Train*> own = schedules_.trains(*one);
        const std::vector<Stop> stops = one->own_stops();
        auto cars = counted(stops);
        std::ranges::stable_sort(cars, std::greater<>(), [](const auto& each) { return each.second; });
        static constexpr std::size_t MOST = 6;
        if (cars.size() > MOST) cars.resize(MOST);
        double rounds = 0.0;
        bool ridden = false;
        for (const Train* train : own)
            if (train->last_round) {
                rounds += *train->last_round;
                ridden = true;
            }
        return Dict{{"id", one->name},
                    {"title", schedules_.title(*one)},
                    {"problem", one->problem},
                    {"trains", own.size()},
                    {"stops", stops.size()},
                    {"carries", carries(cars)},
                    {"last_rounds", ridden ? Value(rounds) : Value()}};
    });
}

// Up to how much of each good a train's cars bring into a stop from the one before it, each car full of
// the good, or of any one of its goods; nothing where it goes right back to that stop, which pays
// nothing for its own.
std::vector<std::pair<Good, double>> Trains::brought_in(const Train& view, std::size_t number) const {
    std::vector<std::pair<Good, double>> found;
    const int at = static_cast<int>(number);
    const Stop& before = view.stops[static_cast<std::size_t>(view.before(at))];
    if (before.cell == view.stops[static_cast<std::size_t>(view.onward(at))].cell) return found;
    for (const Asked& car : before.cars) {
        if (!rolling_.can_carry(*view.engine, car.cargo)) continue;
        for (const Good good : car.cargo.goods) {
            const double carried = rolling_.capacity(good, *view.engine, car.cargo.mixed(), car.generation);
            const auto same = std::ranges::find(found, good, [](const auto& one) { return one.first; });
            if (same != found.end())
                same->second += carried;
            else
                found.emplace_back(good, carried);
        }
    }
    return found;
}

By<Good, bool> Trains::made_near(Cell station) {
    By<Good, bool> found;
    Trade& trade = this->trade();
    const int year = boards().year();
    for (const Near& near : game_.land.grid().within_any(built().station_cells(station), stations().reach(station).collection))
        for (const Building& one : built().buildings_at(near.cell)) {
            for (const auto& [good, amount] : trade.kinds().of(one.kind, year).makes) found[good] = true;
            if (const Port* port = is_port(one.kind) ? trade.ports().at(near.cell) : nullptr)
                for (const auto& [good, amount] : port->month.gives) found[good] = true;
            if (const Recipe* recipe = recipe_of(one.kind)) {
                found[recipe->makes] = true;
                for (const auto& [good, amount] : recipe->also) found[good] = true;
                if (recipe->other) found[recipe->other->makes] = true;
            }
        }
    const auto sent = trade.economy().travellers(trade.economy().post(station), false);
    for (const Good good : all_of<Good>())
        if (is_traveller(good))
            found[good] = std::ranges::any_of(sent, [&](const auto& one) { return one.first == good && one.second > 0; });
        else if (is_wired(good))
            found[good] = false;
    return found;
}

Dict Trains::told_stop(Schedule& schedule, const Train& view, std::size_t number, const Engine& fuel, int asking) {
    static const double SHOWN = least("SHOWN_AMOUNT"), WANTED_LEFT = least("WANTED_LEFT");
    const Engine& engine = *view.engine;
    const Stop& stop = view.stops[number];
    const Cell following = view.stops[static_cast<std::size_t>(view.onward(static_cast<int>(number)))].cell;
    const Cell before = view.stops[static_cast<std::size_t>(view.before(static_cast<int>(number)))].cell;
    Trade& trade = this->trade();
    const StationStore& store = trade.store(stop.cell);
    const StationDemand& demand = trade.demand(following);
    const List supply = trade.supply(stop.cell), wants = trade.wanted(following);
    const auto brought = brought_in(view, number);
    const auto brings = [&](Good good) {
        const auto one = std::ranges::find(brought, good, [](const auto& each) { return each.first; });
        return one == brought.end() ? 0.0 : one->second;
    };

    // What it can take on: what comes to the station or waits there, then what its cars bring in.
    struct Offer {
        Good good;
        double waiting, gathered;
    };
    std::vector<Offer> offers;
    const Goods supplied = store.last_quarter();
    const By<Good, bool> made = made_near(stop.cell);
    for (const Good good : all_of<Good>()) {
        const double waiting = store.held(good);
        if ((made[good] || supplied[good] > 0 || waiting >= SHOWN) && boards().good_exists(good, boards().year()) && rolling_.can_carry(engine, good))
            offers.push_back({good, waiting, supplied[good]});
    }
    const std::size_t here = offers.size();
    for (const auto& [good, amount] : brought)
        if (std::none_of(offers.begin(), offers.begin() + static_cast<std::ptrdiff_t>(here), [&](const Offer& one) { return one.good == good; }) &&
            rolling_.can_carry(engine, good))
            offers.push_back({good, store.held(good), 0.0});

    std::vector<Need> needs;
    List told_offers;
    for (const Offer& one : offers) {
        const std::vector<Need> met = demand.meets(one.good);
        for (const Need need : met)
            if (demand.capacity[need] > 0 && std::ranges::find(needs, need) == needs.end()) needs.push_back(need);
        const Value* known = flow_of(supply, name_of(one.good));
        Dict flow = known != nullptr ? known->dict()
                                     : Dict{{"good", name_of(one.good)}, {"amount", one.waiting}, {"most", 0.0}, {"car", 0.0},
                                            {"average", 0.0},           {"last", 0.0},           {"room", store.limit(one.good)}, {"met", false}};
        flow.set("car", rolling_.capacity(one.good, engine, false, asking));
        bool goes_back = false;
        if (brings(one.good) == 0.0 && one.gathered <= 0 && one.waiting >= SHOWN) {
            double own = 0.0;
            for (const auto& [origin, amount] : store.origins[one.good])
                if (origin == following) own = amount;
            goes_back = one.waiting - own < SHOWN;
        }
        told_offers.push_back(
            Dict{{"flow", std::move(flow)},
                 {"waiting", one.waiting},
                 {"gathered", one.gathered},
                 {"by_train", brings(one.good)},
                 {"goes_back", goes_back},
                 {"wanted", std::ranges::any_of(met, [&](Need need) { return demand.record(need).left >= WANTED_LEFT; })},
                 {"monthly_want", demand.monthly_want(one.good)},
                 {"pay", freight_of(one.good) * trade.price_factor(one.good) * trade.facility_pay(following, one.good) *
                             fare_factor(engine, one.good)},
                 {"tonnes", rolling_.most_tonnes(one.good, engine, asking)},
                 {"mixes", rolling_.can_mix(engine, one.good)}});
    }
    List wanted;
    for (const Need need : needs)
        if (const Value* flow = flow_of(wants, name_of(need))) wanted.push_back(Dict{{"flow", *flow}, {"left", demand.record(need).left}});

    std::vector<std::pair<const Engine*, std::size_t>> taken;
    for (const Train* rider : schedules_.trains(schedule))
        if (std::ranges::find(taken, rider->engine, [](const auto& one) { return one.first; }) == taken.end())
            taken.emplace_back(rider->engine, schedules_.taken(*rider, stop));
    std::string warned;
    for (const auto& [index, leg] : long_legs(view.stops, fuel))
        if (index == number) warned = leg_warning(view.stops, index, leg, fuel);
    const auto rode = schedule.rides.find(static_cast<int>(number));
    const bool ridden = schedule.rides_version == schedule.version && rode != schedule.rides.end();
    return Dict{{"cell", stop.cell},
                {"name", stations().name(stop.cell)},
                {"onward", stations().name(following)},
                {"before", stations().name(before)},
                {"refuel_only", stop.refuel_only},
                {"auto", stop.automatic},
                {"warning", warned},
                {"cars", listed(stop.cars,
                                [&](const Asked& car) {
                                    return Dict{{"goods", goods_of(car.cargo)},
                                                {"generation", rolling_.generation(engine, car.generation)},
                                                {"capacity", car.cargo.mixed() ? 0.0 : rolling_.capacity(car.cargo.good(), engine, false, car.generation)},
                                                {"tonnes", rolling_.most_tonnes(car.cargo, engine, car.generation)},
                                                {"waits", car.wait}};
                                })},
                {"tonnes", rolling_.stop_tonnes(engine, stop)},
                {"taken", listed(taken, [](const auto& one) { return Dict{{"engine", one.first->name}, {"cars", one.second}}; })},
                {"last_ride", ridden ? Value(rode->second) : Value()},
                {"supplies", [&] {
                     List found;
                     for (const Value& one : supply)
                         if (rolling_.can_carry(engine, rail::named<Good>(one["good"].text()))) found.push_back(one);
                     return found;
                 }()},
                {"offers", std::move(told_offers)},
                {"wants", std::move(wanted)}};
}

Value Trains::told(Schedule& schedule, int asking) {
    const std::vector<Train*> own = schedules_.trains(schedule);
    Train view;
    view.stops = schedule.stops;
    view.engine = &schedules_.biggest_engine(schedule);
    // The engine whose fuel the stops warn of: the one with the smallest tank, the first to stand.
    const Engine* fuel = own.empty() ? view.engine : own.front()->engine;
    int places = own.empty() ? view.engine->cars : 0;
    for (const Train* rider : own) {
        const Engine* engine = rider->engine;
        if (engine->tank != 0.0 && (fuel->tank == 0.0 || engine->tank < fuel->tank)) fuel = engine;
        places = std::max(places, engine->cars);
    }
    List stops;
    for (std::size_t k = 0; k < schedule.stops.size(); ++k) stops.push_back(told_stop(schedule, view, k, *fuel, asking));
    return Dict{{"id", schedule.name},
                {"title", schedules_.title(schedule)},
                {"label", schedule.label},
                {"problem", own.empty() ? none_on_sale(schedule) : schedule.problem},
                {"by_hand", schedule.manual},
                {"tank", schedule.tank},
                {"engine", view.engine->name},
                {"trains", listed(own, [](const Train* one) { return one->name; })},
                {"most_cars", Schedules::most_cars()},
                {"places", places},
                {"generation", rolling_.newest_generation(*view.engine)},
                {"stops", std::move(stops)}};
}

// The ways from each stop to the next, each stretch between two stations once, and where the trains
// are: on their way, or standing at a stop.
Value Trains::told_route(const std::vector<Stop>& stops, const Engine& engine, const std::vector<Train*>& riders) {
    List runs, running;
    std::set<std::pair<Cell, Cell>> known;
    for (std::size_t k = 0; k < stops.size(); ++k) {
        const Cell here = stops[k].cell, there = stops[(k + 1) % stops.size()].cell;
        if (here == there || known.count(std::minmax(here, there))) continue;
        const WayPtr way = network_.route(here, there, runs_on(engine));
        if (!way) continue;
        known.insert(std::minmax(here, there));
        List points;
        for (const Point point : way->points) {
            points.push_back(point.x);
            points.push_back(point.y);
        }
        runs.push_back(std::move(points));
    }
    std::vector<std::pair<Cell, int>> standing;
    for (const Train* rider : riders) {
        if (rider->away > 0) continue;
        if (const auto at = spot(*rider)) {
            running.push_back(rail::told(*at));
        } else if (!rider->stops.empty()) {
            const Cell cell = rider->leaving().cell;
            const auto same = std::ranges::find(standing, cell, [](const auto& one) { return one.first; });
            if (same != standing.end())
                ++same->second;
            else
                standing.emplace_back(cell, 1);
        }
    }
    return Dict{{"runs", std::move(runs)},
                {"running", std::move(running)},
                {"standing", listed(standing, [](const auto& one) { return Dict{{"cell", one.first}, {"trains", one.second}}; })}};
}

void Trains::enter_questions(Api& api) {
    api.question("trains", [this](const Args&) { return told_list(); });
    api.question("train", [this](const Args& args) { return told(train_in(args)); });
    api.question("schedules", [this](const Args&) { return told_schedules(); });
    api.question("schedule", [this](const Args& args) { return told(schedule_in(args), args.integer("generation", 0)); });
    api.question("engines", [this](const Args&) -> Value {
        const std::vector<const Engine*> newest = newest_engines();
        List groups;
        for (const EngineKind kind : all_of<EngineKind>()) {
            std::vector<const Engine*> group;
            std::ranges::copy_if(newest, std::back_inserter(group), [&](const Engine* one) { return one->kind == kind; });
            if (group.empty()) continue;
            std::ranges::stable_sort(group, {}, [](const Engine* one) { return std::pair(-one->opens_at, -one->year); });
            groups.push_back(Dict{{"kind", name_of(kind)}, {"engines", listed(group, [](const Engine* one) { return one->name; })}});
        }
        return Dict{{"on_sale", listed(on_sale(), [](const Engine* one) { return one->name; })},
                    {"newest", std::move(groups)},
                    {"wagon_era", rolling_.wagon_era()}};
    });
    api.question("would_stand", [this](const Args& args) -> Value {
        return schedules_.cannot_run(schedule_in(args), engine_named(args.text("engine")));
    });
    api.question("route", [this](const Args& args) -> Value {
        if (args.has("train")) {
            Train& train = train_in(args);
            return told_route(train.stops, *train.engine, {&train});
        }
        const Schedule& schedule = schedule_in(args);
        return told_route(schedule.stops, schedules_.biggest_engine(schedule), schedules_.trains(schedule));
    });
    api.question("note_schedules", [this](const Args&) -> Value {
        return listed(schedules_.all(), [](const auto& one) {
            return Dict{{"name", one->name},
                        {"label", one->label},
                        {"by_hand", one->manual},
                        {"version", one->version},
                        {"problem", one->problem},
                        {"tank", one->tank},
                        {"stops", listed(one->stops, [](const Stop& stop) {
                             return Dict{{"at", stop.cell},
                                         {"refuel_only", stop.refuel_only},
                                         {"auto", stop.automatic},
                                         {"cars", listed(stop.cars, [](const Asked& car) {
                                              return List{goods_of(car.cargo), car.generation, car.wait};
                                          })}};
                         })}};
        });
    });
    api.question("note_trains", [this](const Args&) -> Value {
        Dict found;
        for (const auto& train : trains_) {
            const auto at = spot(*train);
            found.set(train->name,
                      Dict{{"status", train->status},
                           {"at", at ? Value(List{List{at->at.x, at->at.y}, List{at->way.x, at->way.y}}) : Value()},
                           {"along", train->along},
                           {"way", train->path ? train->path->length() : 0.0},
                           {"cleared", train->cleared},
                           {"claims", listed(train->claims,
                                             [&](const Claim& one) {
                                                 return List{network_.grid().cell(one.pass.cell), one.pass.start, one.pass.end, one.soft,
                                                             one.pass.lane};
                                             })},
                           {"length", train->length()},
                           {"waiting", train->waiting},
                           {"asked", train->asked},
                           {"pace", train->pace},
                           {"heading", train->heading},
                           {"arrivals", train->arrivals},
                           {"cars", listed(train->cars(), [](const Car& car) { return List{name_of(car.good), car.load, car.tare}; })},
                           {"takings", train->takings},
                           {"last_round", train->last_round ? Value(*train->last_round) : Value()},
                           {"leg", train->leg}});
        }
        return found;
    });
}

}  // namespace rail
