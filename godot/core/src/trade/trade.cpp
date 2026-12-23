#include "trade.hpp"

#include <algorithm>

#include "../building/building.hpp"
#include "../money/boards.hpp"
#include "../money/goods.hpp"
#include "../money/money.hpp"
#include "../money/prices.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trains/trains.hpp"
#include "events.hpp"

namespace rail {

namespace {

struct Pays {
    By<Good, bool> goods;
    double times = 1.0;
};

const Pays& pays_more(Facility facility) {
    static const By<Facility, Pays> PAYS_MORE(table("facilities", "PAYS_MORE"), {}, [](const Value& read) {
        Pays found;
        for (const Good good : names_in<Good>(read[0])) found.goods[good] = true;
        found.times = read[1].real();
        return found;
    });
    return PAYS_MORE[facility];
}

double month_cost(double amount, double held, double price) {
    static const double DELIVERED_SHARE = table("facilities", "DELIVERED_SHARE").real();
    const double taken = std::min(amount, std::max(held, 0.0));
    return (taken * DELIVERED_SHARE + amount - taken) * price;
}

// In the order of their names, as the Python game has them use up what the station holds.
std::vector<Facility> by_name(const std::set<Facility>& facilities) {
    std::vector<Facility> found(facilities.begin(), facilities.end());
    std::ranges::sort(found, {}, name_of<Facility>);
    return found;
}

}  // namespace

Trade::Trade(Game& game)
    : game_(game),
      kinds_(game.module<Boards>(), in_eastern_bloc(game.land.bounds)),
      ports_(game.built, game.module<Boards>(), [this](Cell cell, BuildingKind kind) { return owners_.controls({kind, cell}); }),
      owners_(game, kinds_, ports_, ledger_),
      towns_(game.land, game.built) {}

void Trade::load(const Dict& start) {
    const Value* read = start.find("trade");
    if (read == nullptr) return;
    for (const Value& one : (*read)["stores"].list()) stores_.emplace(one[0].cell(), StationStore(one[1]));
    const Boards& boards = game_.module<Boards>();
    for (const Value& one : (*read)["demand"].list()) demands_.emplace(one[0].cell(), StationDemand(boards, one[1]));
    ports_.load((*read)["ports"]);
    ledger_.load((*read)["ledger"]);
    owners_.load((*read)["owners"]);
    towns_.load((*read)["towns"]);
    for (const Value& one : (*read)["towns_of"].list())
        towns_of_[one[0].cell()] = {static_cast<int>(one[1].integer()), static_cast<int>(one[2].integer())};
    const Value& pilgrims = (*read)["pilgrims"];
    pilgrims_ = {static_cast<int>(pilgrims["town"].integer()), static_cast<int>(pilgrims["months"].integer()),
                 pilgrims["pay"].real()};
}

void Trade::save(Dict& start) const {
    const auto by_cell = [](const auto& held) {
        return listed(held, [](const auto& one) { return List{one.first, one.second.value()}; });
    };
    start.set("trade", Dict{{"stores", by_cell(stores_)}, {"demand", by_cell(demands_)},
                             {"ports", ports_.value()},
                             {"ledger", ledger_.value()},
                             {"owners", owners_.value()},
                             {"towns", towns_.value()},
                             {"towns_of", listed(towns_of_, [](const auto& one) {
                                  return List{one.first, one.second.first, one.second.second};
                              })},
                             {"pilgrims", Dict{{"town", pilgrims_.town}, {"months", pilgrims_.months},
                                                {"pay", pilgrims_.pay}}}});
}

void Trade::enter(Api& api) {
    enter_shares(api);
    enter_stations(api);
    api.question("note_stations", [this](const Args&) -> Value {
        Dict found;
        for (const Cell station : game_.built.stations()) {
            const auto cell = std::to_string(station.row) + "|" + std::to_string(station.col);
            const StationStore& held = store(station);
            Dict one = held.value().dict();
            Dict room;
            for (const Good good : held.freight()) room.set(name_of(good), held.room(good));
            one.set("room", std::move(room));
            one.set("demand", demand(station).value());
            one.set("town", town_of(station));
            one.set("fare", facility_pay(station, Good::PASSENGERS));
            found.set(cell, std::move(one));
        }
        return found;
    });
}

void Trade::month(const Turn& turn) {
    if (turn.new_year()) kinds_.forget();
    ports_.sync();
    Money& money = game_.module<Money>();
    money.close_month(turn.year);
    supply_facilities();
    const Stations& stations = game_.module<Works>().stations();
    const int era = game_.module<Boards>().wagons();
    money.spend(sum_of(game_.built.stations(), [&](Cell one) { return stations.upkeep(one, era); }), "station upkeep");
    money.spend(track_upkeep(game_.built.track()), "track upkeep");
    money.spend(game_.module<Trains>().crew_wages(), "crew wages");
    lead_pilgrims(turn);
}

void Trade::lead_pilgrims(const Turn& turn) {
    static const int NEAR = static_cast<int>(table("station_trade", "TOWN_NEAR").integer());
    if (pilgrims_.months > 0 && --pilgrims_.months == 0) pilgrims_ = {};
    for (const Event& event : events()) {
        if (event.year != turn.year || event.month != turn.month || event.pilgrims == 1.0) continue;
        if (event.east_only && !kinds_.east()) continue;
        std::optional<Cell> stands;
        for (const Cell cell : game_.built.cells())
            for (const Building& one : game_.built.buildings_at(cell))
                if (one.kind == BuildingKind::ST_PETERS && (!stands || cell < *stands)) stands = cell;
        pilgrims_ = {stands ? towns_.most_in(game_.land.grid().within(*stands, NEAR)) : 0, pilgrim_months(), event.pilgrims};
    }
}

int Trade::town_of(Cell station) {
    const auto held = towns_of_.find(station);
    if (held != towns_of_.end() && held->second.second == year()) return held->second.first;
    const Reach reach = game_.module<Works>().stations().reach(station);
    const int town = towns_.most_in(game_.land.grid().within_any(game_.built.station_cells(station), reach.delivery));
    towns_of_[station] = {town, year()};
    return town;
}

void Trade::station_moved(Cell from, Cell to) {
    towns_of_.erase(from);
    if (auto held = stores_.extract(from)) {
        held.key() = to;
        stores_.insert(std::move(held));
    }
    if (auto wanted = demands_.extract(from)) {
        wanted.key() = to;
        demands_.insert(std::move(wanted));
    }
}

void Trade::station_gone(Cell station) {
    towns_of_.erase(station);
    stores_.erase(station);
    demands_.erase(station);
}

int Trade::year() const { return game_.module<Boards>().year(); }

StationStore& Trade::store(Cell station) {
    StationStore& found = stores_[station];
    const Stations& stations = game_.module<Works>().stations();
    found.cars = station_cars(stations.level(station), stations.storage(station));
    found.generation = game_.module<Boards>().wagons();
    return found;
}

StationDemand& Trade::demand(Cell station) {
    const auto [found, fresh] = demands_.try_emplace(station, game_.module<Boards>());
    if (fresh) found->second.year = year();
    return found->second;
}

double Trade::price_factor(Good good) const {
    static const By<Good, double> TRANSIT_PAY(table("railway", "TRANSIT_PAY"), 1.0,
                                              [](const Value& one) { return one.real(); });
    return TRANSIT_PAY[good] * history_price(good, year()) * game_.module<Boards>().price(good);
}

double Trade::facility_pay(Cell station, Good good) {
    double pay = 1.0;
    for (const Facility facility : game_.module<Works>().stations().facilities(station))
        if (pays_more(facility).goods[good]) pay *= pays_more(facility).times;
    if (good == Good::PASSENGERS && pilgrims_.town != 0 && town_of(station) == pilgrims_.town) pay *= pilgrims_.pay;
    return pay;
}

std::vector<double> Trade::worth_at(Cell station, const std::vector<Load>& cargo) {
    std::vector<Load> travellers;
    std::ranges::copy_if(cargo, std::back_inserter(travellers), [](const Load& one) { return is_traveller(one.first); });
    const std::vector<double> fares = demand(station).worth(travellers);
    std::vector<double> earned;
    std::size_t next = 0;
    for (const auto& [good, amount] : cargo)
        earned.push_back(is_traveller(good) ? fares[next++] * price_factor(good) * facility_pay(station, good) : 0.0);
    return earned;
}

void Trade::hand_out_now(Cell, Good, double) {}

void Trade::pay_for(Cell station, Need need, Good good, double amount) {
    demand(station).use(need, amount);
    earn_freight(station, good, amount);
}

void Trade::earn_freight(Cell station, Good good, double amount) {
    const double earned = freight_of(good) * amount * price_factor(good) * facility_pay(station, good);
    game_.module<Money>().earn(earned, "cargo");
}

void Trade::sell_own(Good good, double amount) {
    game_.module<Money>().earn(game_.module<Boards>().market_price(good) * amount, "owned buildings");
}

double Trade::facility_cost(Cell station, Facility facility) {
    const FacilityRules& rules = rules_of(facility);
    return month_cost(rules.amount, store(station).held(rules.good), game_.module<Boards>().market_price(rules.good));
}

void Trade::supply_facilities() {
    Sum cost;
    for (const Cell station : game_.built.stations()) {
        for (const Facility facility : by_name(game_.module<Works>().stations().facilities(station))) {
            const auto& [good, amount, level, placed, by_shed] = rules_of(facility);
            StationStore& held = store(station);
            cost += facility_cost(station, facility);
            const double taken = std::min(amount, held.held(good));
            const double stocked = std::min(taken, held.stockpile[good]);
            if (stocked > 0) held.stockpile[good] -= stocked;
            if (taken - stocked > 0) held.release(good, taken - stocked);
            if (taken > 0) held.moved().handed.add({named<Need>(name_of(good)), good}, taken);
        }
    }
    if (cost > 0) game_.module<Money>().spend(cost, "station facilities");
}

}  // namespace rail
