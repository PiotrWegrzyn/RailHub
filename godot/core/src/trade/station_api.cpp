// What windows ask of a station: what it holds, what comes to it, what is wanted of it and how each good
// went through it (railroads.ui.station_stock, station_traffic, route_map).
#include <algorithm>
#include <ranges>
#include <tuple>

#include "../building/building.hpp"
#include "../money/prices.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trains/trains.hpp"
#include "points.hpp"
#include "trade.hpp"

namespace rail {

namespace {

double least(const char* what) { return table("windows", what).real(); }

// Something at a glance: how much there is now, the most there could be in a month, how much a car of the
// era holds, and how much there was last month and a month on average over the last quarter.
struct Flow {
    std::string name;
    double amount = 0.0, most = 0.0, car = 0.0, average = 0.0, last = 0.0;
    double room = 0.0;  // the most of a good the station can hold
    bool met = false;   // for a need, of which what is still wanted counts

    Value value() const {
        return Dict{{"good", name},       {"amount", amount}, {"most", most}, {"car", car},
                    {"average", average}, {"last", last},     {"room", room}, {"met", met}};
    }
};

void most_first(std::vector<Flow>& flows) {
    std::ranges::sort(flows, {}, [](const Flow& one) { return std::tuple(-one.amount, -one.average, -one.most, one.name); });
}

Flow empty_of(const StationStore& held, Good good) {
    return {name_of(good), held.held(good), 0.0, held.car(good), 0.0, 0.0, held.limit(good), false};
}

std::vector<Flow> supply_flows(const StationStore& held, const StationDemand& demand, const Goods& most_made) {
    static const double SHOWN = least("SHOWN_AMOUNT");
    const Goods last = held.came(1), usual = held.came(quarter());
    std::vector<Flow> found;
    for (const Good good : all_of<Good>()) {
        const double made = is_traveller(good) ? demand.sent(named<Need>(name_of(good))) : most_made[good];
        Flow flow = empty_of(held, good);
        flow.most = std::max({made, last[good], usual[good]});
        flow.average = usual[good];
        flow.last = last[good];
        if (std::max(flow.amount, flow.most) >= SHOWN) found.push_back(flow);
    }
    most_first(found);
    return found;
}

std::vector<Flow> demand_flows(const StationStore& held, const StationDemand& demand) {
    static const double SHOWN = least("SHOWN_AMOUNT");
    static const auto GOOD = [] {
        By<Need, std::optional<Good>> found;
        for (const Good good : all_of<Good>())
            for (const Need need : all_of<Need>())
                if (name_of(good) == name_of(need)) found[need] = good;
        return found;
    }();
    std::vector<Flow> found;
    for (const Need need : all_of<Need>()) {
        const double most = demand.capacity[need];
        if (most < SHOWN) continue;
        Flow flow;
        flow.name = name_of(need);
        flow.amount = demand.record(need).left;
        flow.average = demand.usually_short(need);
        flow.last = demand.last_short(need).value_or(most);
        flow.most = std::max({most, flow.average, flow.last});
        flow.car = GOOD[need] ? held.car(*GOOD[need]) : 0.0;
        flow.met = true;
        found.push_back(flow);
    }
    most_first(found);
    return found;
}

List values(const std::vector<Flow>& flows) {
    return listed(flows, [](const Flow& one) { return one.value(); });
}

// How much of a good went one way last month, and a month on average over the last quarter.
struct Went {
    double last = 0.0, usual = 0.0;
    double most() const { return std::max(last, usual); }
    Value value() const { return List{last, usual}; }
};

double of_good(const Tally<TakenFor>& taken, Good good) {
    return sum_of(taken, [&](const auto& one) { return one.first.second == good ? one.second : 0.0; });
}

Flow named_or(const std::vector<Flow>& flows, const std::string& name, const Flow& otherwise) {
    const auto found = std::ranges::find(flows, name, &Flow::name);
    return found == flows.end() ? otherwise : *found;
}

}  // namespace

List Trade::supply(Cell station) {
    return values(supply_flows(store(station), demand(station), economy_.most_made(economy_.post(station))));
}

List Trade::wanted(Cell station) { return values(demand_flows(store(station), demand(station))); }

List Trade::traffic(Cell station) {
    static const double SHOWN = least("SHOWN_AMOUNT");
    const StationStore& held = store(station);
    const std::vector<Flow> supplied = supply_flows(held, demand(station), economy_.most_made(economy_.post(station)));
    const std::vector<Flow> wanting = demand_flows(held, demand(station));
    const Goods came_last = held.came(1), came_usual = held.came(quarter());
    const Moved last = held.went(1), usual = held.went(quarter());

    struct Way {
        double busy;
        std::string name;
        Value value;
    };
    std::vector<Way> found;
    for (const Good good : all_of<Good>()) {
        std::vector<std::pair<Need, Went>> met;
        for (const Need need : all_of<Need>()) {
            const TakenFor taken = {need, good};
            const Went went = {last.handed.of(taken) + last.at_once.of(taken), usual.handed.of(taken) + usual.at_once.of(taken)};
            if (went.usual != 0.0) met.emplace_back(need, went);
        }
        std::ranges::sort(met, {}, [](const auto& one) { return std::pair(-one.second.usual, name_of(one.first)); });
        const Went came = {came_last[good], came_usual[good]};
        const Went unloaded = {last.unloaded.of(good), usual.unloaded.of(good)};
        const Went at_once = {of_good(last.at_once, good), of_good(usual.at_once, good)};
        const Went handed = {of_good(last.handed, good), of_good(usual.handed, good)};
        const Went loaded = {std::max(0.0, last.loaded.of(good)), std::max(0.0, usual.loaded.of(good))};
        Went stored;
        if (!is_traveller(good))
            stored = {std::max(0.0, unloaded.last - at_once.last), std::max(0.0, unloaded.usual - at_once.usual)};
        const std::array ways = {came, stored, at_once, handed, loaded};
        if (std::ranges::none_of(ways, [&](const Went& way) { return way.most() >= SHOWN; })) continue;
        const std::string name = name_of(good);
        const auto needs = listed(met, [&](const auto& one) {
            Flow none;
            none.name = name_of(one.first);
            none.met = true;
            return Dict{{"need", named_or(wanting, none.name, none).value()}, {"took", one.second.value()}};
        });
        double busy = 0.0;
        for (const Went& way : ways) busy += way.usual;
        found.push_back({held.car(good) > 0 ? busy / held.car(good) : 0.0, name,
                         Dict{{"good", name},
                              {"supply", named_or(supplied, name, empty_of(held, good)).value()},
                              {"needs", needs},
                              {"came", came.value()},
                              {"unloaded", unloaded.value()},
                              {"stored", stored.value()},
                              {"at_once", at_once.value()},
                              {"handed", handed.value()},
                              {"loaded", loaded.value()}}});
    }
    std::ranges::sort(found, {}, [](const Way& one) { return std::pair(-one.busy, one.name); });
    return listed(found, [](const Way& one) { return one.value; });
}

Dict Trade::about(Cell station) {
    Works& works = game_.module<Works>();
    Dict found = works.about(station);
    const StationStore& held = store(station);
    const int town = town_of(station);
    List shared;
    for (const Cell other : game_.built.stations())
        if (other != station && town_of(other) == town) shared.push_back(works.stations().name(other));
    Dict facilities = found.at("facilities").dict();
    for (const Facility one : all_of<Facility>()) {
        Dict told = facilities.at(name_of(one)).dict();
        told.set("cost", facility_cost(station, one));
        facilities.set(name_of(one), std::move(told));
    }
    Trains& trains = game_.module<Trains>();
    List calling;
    for (const auto& train : trains.all())
        if (std::ranges::find(train->stops, station, &Stop::cell) != train->stops.end())
            calling.push_back(Dict{{"id", train->name}, {"name", trains.title(*train)}});
    found.set("joined", trains.joined(station));
    found.set("trains", std::move(calling));
    found.set("facilities", std::move(facilities));
    found.set("move_price", station_price(game_.module<Boards>().wagons()));
    found.set("town", town);
    found.set("town_shared_with", std::move(shared));
    found.set("cars", held.cars);
    found.set("storage_adds", storage_cars(works.stations().storage(station)));
    found.set("hands_to", reached_from(station));
    found.set("supply", supply(station));
    found.set("demand", wanted(station));
    found.set("traffic", traffic(station));
    return found;
}

void Trade::enter_stations(Api& api) {
    const auto stands = [this](Cell cell) {
        const Station* station = game_.built.station_at(cell);
        return station != nullptr && !station->main;
    };
    api.question("station", [this, stands](const Args& args) -> Value {
        const Cell station = args.cell("station");
        return stands(station) ? Value(about(station)) : Value();
    });
    // What went through it month by month, the one under way first.
    api.question("moved", [this, stands](const Args& args) -> Value {
        const Cell station = args.cell("station");
        if (!stands(station)) return List{};
        const auto taken = [](const Tally<TakenFor>& tally) {
            Tally<Good> goods;
            for (const auto& [one, amount] : tally) goods.add(one.second, amount);
            return as_dict(goods);
        };
        const auto told = [&](const Moved& month) {
            return Dict{{"unloaded", as_dict(month.unloaded)}, {"loaded", as_dict(month.loaded)},
                        {"at_once", taken(month.at_once)}, {"handed", taken(month.handed)}};
        };
        const StationStore& held = store(station);
        List months;
        months.push_back(told(held.moved()));
        for (const Moved& month : std::views::reverse(held.months_moved())) months.push_back(told(month));
        return months;
    });
    api.question("stations", [this](const Args&) -> Value {
        Stations& stations = game_.module<Works>().stations();
        return listed(game_.built.stations(), [&](Cell cell) {
            const Point middle = game_.land.grid().centre(cell);
            return Dict{{"cell", cell},
                        {"at", List{middle.x, middle.y}},
                        {"name", stations.name(cell)},
                        {"level", stations.level(cell)},
                        {"cars", store(cell).cars},
                        {"supply", supply(cell)},
                        {"demand", wanted(cell)}};
        });
    });
    api.question("marks", [this](const Args& args) -> Value {
        static const double LEAST_MADE = least("LEAST_MADE"), LEAST_WANTED = least("LEAST_WANTED");
        const Good good = named<Good>(args.text("good"));
        const bool known = game_.module<Boards>().good_exists(good, year());
        List found;
        for (const Cell cell : game_.built.stations()) {
            const double gathered = known ? store(cell).last_quarter()[good] : 0.0;
            const double comes = gathered > LEAST_MADE ? gathered / quarter() : 0.0;
            const double wanting = demand(cell).usual_want(good);
            if (std::max(comes, wanting) >= LEAST_WANTED)
                found.push_back(Dict{{"cell", cell}, {"wanted", wanting}, {"comes", comes}});
        }
        return found;
    });
}

}  // namespace rail
