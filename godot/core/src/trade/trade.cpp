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
#include "amounts.hpp"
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
      ports_(game.land, game.built, game.module<Boards>(), kinds_,
             [this](Cell cell, BuildingKind kind) { return owners_.controls({kind, cell}); }),
      owners_(game, kinds_, ports_, ledger_),
      economy_(game, kinds_, ports_, owners_),
      towns_(game.land, game.built) {}

void Trade::load(const Dict& start) {
    const Value* read = start.find("trade");
    if (read == nullptr) {  // a game that begins
        owners_.load(Value());
        towns_.load(Value());
        return;
    }
    for (const Value& one : (*read)["stores"].list()) stores_.emplace(one[0].cell(), StationStore(one[1]));
    const Boards& boards = game_.module<Boards>();
    for (const Value& one : (*read)["demand"].list()) demands_.emplace(one[0].cell(), StationDemand(boards, one[1]));
    ports_.load((*read)["ports"]);
    ledger_.load((*read)["ledger"]);
    owners_.load((*read)["owners"]);
    economy_.load((*read)["economy"]);
    towns_.load((*read)["towns"]);
    for (const Value& one : (*read)["towns_of"].list())
        towns_of_[one[0].cell()] = {static_cast<int>(one[1].integer()), static_cast<int>(one[2].integer())};
    const Value& pilgrims = (*read)["pilgrims"];
    pilgrims_ = {static_cast<int>(pilgrims["town"].integer()), static_cast<int>(pilgrims["months"].integer()),
                 pilgrims["pay"].real()};
    // Towns counted anew have other numbers.
    if (!(*read)["towns"] && pilgrims_.months > 0) pilgrims_.town = pilgrims_town();
}

void Trade::save(Dict& start) const {
    const auto by_cell = [](const auto& held) {
        return listed(held, [](const auto& one) { return List{one.first, one.second.value()}; });
    };
    start.set("trade", Dict{{"stores", by_cell(stores_)}, {"demand", by_cell(demands_)},
                             {"ports", ports_.value()},
                             {"ledger", ledger_.value()},
                             {"owners", owners_.value()},
                             {"economy", economy_.value()},
                             {"towns", towns_.value()},
                             {"towns_of", listed(towns_of_, [](const auto& one) {
                                  return List{one.first, one.second.first, one.second.second};
                              })},
                             {"pilgrims", Dict{{"town", pilgrims_.town}, {"months", pilgrims_.months},
                                                {"pay", pilgrims_.pay}}}});
}

// The towns are counted anew. A map whose middle comes to lie in the old Eastern Bloc, or out of it, has other
// rules from now on, but last month its buildings wanted what they did.
void Trade::moved(Dict& saved, const Move& move) const {
    Dict& trade = saved["trade"].dict();
    trade.set("towns", Value());
    trade.set("towns_of", List());
    const Kinds rules(game_.module<Boards>(), in_eastern_bloc(saved["land"]["bounds"]));
    if (rules.east() != kinds_.east()) trade.set("economy", economy_.value(rules));
    Economy::move(trade["economy"].dict(), move);
}

void Trade::enter(Api& api) {
    enter_shares(api);
    enter_stations(api);
    enter_works(api);
    enter_goods(api);
    enter_ports(api);
    enter_lenses(api);
    enter_preview(api);
    api.question("note_towns", [this](const Args&) { return towns_.value(); });
    api.question("note_ports", [this](const Args&) { return ports_.value(); });
    api.question("note_stations", [this](const Args&) -> Value {
        Dict found;
        for (const Cell station : game_.built.stations()) {
            const auto cell = std::to_string(station.row) + "|" + std::to_string(station.col);
            const StationStore& held = store(station);
            Dict one = held.value().dict();
            Dict room;
            for (const Good good : held.freight())
                if (held.held(good) > EPSILON) room.set(name_of(good), held.room(good));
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
    if (turn.new_year()) forget_year();
    const std::vector<StationMonth> stations = trade_once();
    settle(stations);
    turn_demand(stations);
    Money& money = game_.module<Money>();
    money.close_month(turn.year);
    supply_facilities();
    const Stations& places = game_.module<Works>().stations();
    const int era = game_.module<Boards>().wagons();
    money.spend(sum_of(game_.built.stations(), [&](Cell one) { return places.upkeep(one, era); }), "station upkeep");
    money.spend(track_upkeep(game_.built.rails().track(), game_.land.rails().grid().fine()), "track upkeep");
    money.spend(game_.module<Trains>().crew_wages(), "crew wages");
    for (const auto part : {&StationMonth::owned_brought, &StationMonth::owned_reserved})
        for (const StationMonth& one : stations)
            for (const Good good : all_of<Good>())
                if ((one.*part)[good] > 0) sell_own(good, (one.*part)[good]);
    for (const StationMonth& one : stations)
        for (const auto& [taken, amount] : one.handed_for) earn_freight(one.station, taken.second, amount);
}

void Trade::forget_year() {
    kinds_.forget();
    economy_.forget();
}

std::vector<StationMonth> Trade::trade_once() {
    ports_.draw_new();
    ports_.begin_month();
    std::vector<StationMonth> stations = orders();
    economy_.trade(stations);
    settle_ports();
    keep_books();
    return stations;
}

std::vector<StationMonth> Trade::orders() {
    Trains& trains = game_.module<Trains>();
    std::vector<StationMonth> found;
    for (const Cell station : trains.connected()) {
        const StationStore& held = store(station);
        StationMonth& one = found.emplace_back();
        one.station = station;
        for (const Good good : all_of<Good>()) {
            const double stockpile = is_traveller(good) ? 0.0 : held.stockpile[good];
            one.brought[good] = held.brought[good] + stockpile;
            one.room[good] = std::max(held.limit(good) - held.reserved[good] - held.brought[good] - stockpile, 0.0);
        }
        for (const auto& [good, amount] : trains.room_at(station)) one.trains_room[good] = amount;
    }
    return found;
}

void Trade::settle(const std::vector<StationMonth>& stations) {
    for (const StationMonth& one : stations) {
        StationStore& held = store(one.station);
        for (const Good good : all_of<Good>()) {
            if (one.owned_brought[good] > 0) held.bring(good, {{Origin(one.station), one.owned_brought[good]}});
            if (one.owned_reserved[good] > 0) held.reserve(good, one.owned_reserved[good]);
            if (one.handed[good] > 0) {
                const double from_trains = std::min(one.handed[good], held.brought[good]);
                held.release(good, from_trains);
                if (one.handed[good] > from_trains)
                    held.stockpile[good] = std::max(0.0, held.stockpile[good] - (one.handed[good] - from_trains));
            }
            held.stockpile[good] += one.gathered[good];
        }
        for (const auto& [taken, amount] : one.handed_for) {
            demand(one.station).use(taken.first, amount);
            held.moved().handed.add(taken, amount);
        }
    }
}

void Trade::settle_ports() {
    const Market& market = economy_.market();
    const auto port_at = [&](Cell cell) { return market.find(*ports_.kind_at(cell), cell); };
    ports_.settle({[&](Cell cell, Need need) {
                       const Want* want = market.want_of(*port_at(cell), need);
                       return want == nullptr ? 0.0 : want->got;
                   },
                   [&](Cell cell, Good good) -> std::optional<double> {
                       const Make* make = market.make_of(*port_at(cell), good);
                       if (make == nullptr) return std::nullopt;
                       return make->most > EPSILON ? std::min(make->given / make->most, 1.0) : 0.0;
                   }});
}

void Trade::keep_books() {
    const Market& market = economy_.market();
    std::vector<std::pair<Ledger::Place, Ledger::Month>> month;
    month.reserve(market.groups.size());
    for (const BuildingKind kind : all_of<BuildingKind>())
        for (const int at : market.of_kind[kind]) {
            const Group& group = market.groups[at];
            auto& [place, one] = month.emplace_back(Ledger::Place(kind, group.cell), Ledger::Month());
            one.satisfaction = group.satisfaction;
            for (int i = group.makes.first; i < group.makes.last; ++i) {
                const Make& make = market.makes[i];
                one.taken.output += make.given * price_of(make.good);
                one.taken.sold += make.sent * price_of(make.good);
                one.taken.freight += make.sent * freight_of(make.good);
            }
        }
    ledger_.record(month, std::max(0, game_.months() - 1));
}

void Trade::turn_demand(const std::vector<StationMonth>& stations) {
    std::map<Cell, std::pair<Needs, Needs>> months;
    for (const Cell station : game_.built.stations()) {
        const Market::Post& around = economy_.post(station);
        StationStore& held = store(station);
        Goods got;
        const auto traded = std::ranges::find(stations, station, &StationMonth::station);
        held.traded = traded != stations.end();
        if (held.traded)
            for (const Good good : all_of<Good>())
                got[good] = traded->gathered[good] + (traded->owned_brought[good] + traded->owned_reserved[good]);
        Needs all = economy_.needed(around, false), homes = economy_.needed(around, true);
        for (const auto& [good, amount] : economy_.travellers(around, false)) {
            held.board(good, amount);
            got[good] = held.stockpile[good];
            all[need_of(good)] = amount;
        }
        for (const auto& [good, amount] : economy_.travellers(around, true)) homes[need_of(good)] = amount;
        held.count_month(got);
        for (const Need need : all_of<Need>()) homes[need] = all[need] > 0 ? std::min(homes[need] / all[need], 1.0) : 0.0;
        months[station] = {wanted_around(station), homes};
    }
    for (const auto& [station, month] : months) {
        demand(station).year = year();
        demand(station).turn_month(month.first, month.second);
    }
}

Needs Trade::wanted_around(Cell station) {
    const Market::Post& around = economy_.post(station);
    Needs found = economy_.needed(around, false);
    const Needs local = economy_.from_around(around);
    for (const Need need : all_of<Need>()) {
        found[need] -= local[need];
        if (found[need] <= EPSILON) found[need] = 0.0;
    }
    for (const auto& [good, amount] : economy_.travellers(around, false)) found[need_of(good)] = amount;
    return found;
}

void Trade::lead_pilgrims(const Turn& turn) {
    if (pilgrims_.months > 0 && --pilgrims_.months == 0) pilgrims_ = {};
    for (const Event& event : events()) {
        if (event.year != turn.year || event.month != turn.month || event.pilgrims == 1.0) continue;
        if (event.east_only && !kinds_.east()) continue;
        pilgrims_ = {pilgrims_town(), pilgrim_months(), event.pilgrims};
    }
}

int Trade::pilgrims_town() const {
    static const int NEAR = static_cast<int>(table("station_trade", "TOWN_NEAR").integer());
    std::optional<Cell> stands;
    for (const Cell cell : game_.built.cells())
        for (const Building& one : game_.built.buildings_at(cell))
            if (one.kind == BuildingKind::ST_PETERS && (!stands || cell < *stands)) stands = cell;
    return stands ? towns_.most_in(game_.land.grid().within(*stands, NEAR)) : 0;
}

int Trade::town_of(Cell station) {
    const auto held = towns_of_.find(station);
    if (held != towns_of_.end() && held->second.second == year()) return held->second.first;
    const Reach reach = game_.module<Works>().stations().reach(station);
    const int town = towns_.most_in(game_.land.grid().within_any(game_.built.station_cells(station), reach.delivery));
    towns_of_[station] = {town, year()};
    return town;
}

void Trade::station_built(Cell station) { demand(station).count_again(wanted_around(station)); }

void Trade::station_moved(Cell from, Cell to) {
    towns_of_.erase(from);
    if (auto held = stores_.extract(from)) {
        held.key() = to;
        held.mapped().traded = false;
        stores_.insert(std::move(held));
    }
    if (auto wanted = demands_.extract(from)) {
        wanted.key() = to;
        demands_.insert(std::move(wanted));
    }
    station_built(to);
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
    const StationStore& held = store(station);
    std::vector<Load> travellers, goods;
    std::map<Good, double> room;
    for (const auto& [good, amount] : cargo) {
        if (is_traveller(good)) {
            travellers.emplace_back(good, amount);
            continue;
        }
        double& left = room.try_emplace(good, held.room(good)).first->second;
        goods.emplace_back(good, std::min(amount, left));
        left -= goods.back().second;
    }
    const std::vector<double> fares = travellers.empty() ? std::vector<double>() : demand(station).worth(travellers);
    const std::vector<double> taken = goods.empty() ? std::vector<double>() : economy_.would_take(station, goods);
    std::vector<double> earned;
    std::size_t next_fare = 0, next_good = 0;
    for (const auto& [good, amount] : cargo) {
        const double base = is_traveller(good) ? fares[next_fare++] : freight_of(good) * taken[next_good++];
        earned.push_back(base == 0.0 ? 0.0 : base * price_factor(good) * facility_pay(station, good));
    }
    return earned;
}

void Trade::hand_out_now(Cell station, Good good, double unloaded) {
    if (is_traveller(good)) return;
    StationStore& held = store(station);
    for (const auto& [need, amount] : economy_.hand_out(station, good, held.brought[good])) {
        held.release(good, amount);
        pay_for(station, need, good, amount);
        const double at_once = std::min(amount, unloaded);
        unloaded -= at_once;
        if (at_once > 0) held.moved().at_once.add({need, good}, at_once);
        if (amount > at_once) held.moved().handed.add({need, good}, amount - at_once);
    }
}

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
    return month_cost(rules.amount, store(station).unreserved(rules.good), game_.module<Boards>().market_price(rules.good));
}

void Trade::supply_facilities() {
    Sum cost;
    for (const Cell station : game_.built.stations()) {
        for (const Facility facility : by_name(game_.module<Works>().stations().facilities(station))) {
            const auto& [good, amount, level, placed, by_shed] = rules_of(facility);
            StationStore& held = store(station);
            cost += facility_cost(station, facility);
            const double taken = std::min(amount, held.unreserved(good));
            const double stocked = std::min(taken, held.stockpile[good]);
            if (stocked > 0) held.stockpile[good] -= stocked;
            if (taken - stocked > 0) held.release(good, taken - stocked);
            if (taken > 0) held.moved().handed.add({named<Need>(name_of(good)), good}, taken);
        }
    }
    if (cost > 0) game_.module<Money>().spend(cost, "station facilities");
}

}  // namespace rail
