// The player's stations by name: the list of them, and raising them, their storage, their engine
// sheds and what stands in them.
#include "../money/money.hpp"
#include "building.hpp"

namespace rail {

namespace {

const char* const NO_STATION = "There is no station here.";

}  // namespace

Dict Works::about(Cell station) {
    const std::set<Facility> built = stations_.facilities(station);
    const std::optional<Cell> shed = game_.built.shed_of(station);
    const Reach reach = stations_.reach(station);
    const auto maybe = [](std::optional<double> price) { return price ? Value(*price) : Value(); };
    Dict facilities;
    for (const Facility one : all_of<Facility>())
        facilities.set(name_of(one),
                       Dict{{"built", built.contains(one)},
                            {"price", facility_costs(one)}});
    return Dict{
        {"cell", station},
        {"name", stations_.name(station)},
        {"level", stations_.level(station)},
        {"most_level", Stations::most_level()},
        {"gives", reach.delivery},
        {"gathers", reach.collection},
        {"storage", stations_.storage(station)},
        {"storage_price", stations_.storage_price(station, era())},
        {"upgrade_price", maybe(stations_.raise_price(station, era()))},
        {"platforms", listed(game_.built.platforms(station), [](Cell cell) { return cell; })},
        {"platforms_left", stations_.platforms_left(station)},
        {"upkeep", stations_.upkeep(station, era())},
        {"facilities", facilities},
        {"shed", shed ? Value(Dict{{"cell", *shed},
                                   {"level", stations_.shed_level(*shed)},
                                   {"price", maybe(stations_.raise_shed_price(*shed))}})
                      : Value()},
    };
}

double Works::upkeep() const {
    double sum = 0.0;
    for (const Cell station : game_.built.stations()) sum += stations_.upkeep(station, era());
    return sum;
}

std::optional<Dict> Works::unpaid(std::optional<double> price, std::string_view line) {
    if (!price) return refused("It can't go any higher.");
    Money& money = game_.module<Money>();
    if (const Problem short_of = money.short_of(*price, "That")) return refused(*short_of);
    money.spend(*price, line);
    return std::nullopt;
}

void Works::enter_stations(Api& api) {
    api.question("station_places", [this](const Args& args) -> Value {
        if (args.has("station")) {
            const Cell station = args.cell("station");
            const Station* found = game_.built.station_at(station);
            return found == nullptr || found->main ? Value() : Value(about(station));
        }
        return listed(game_.built.stations(), [this](Cell cell) {
            const Reach reach = stations_.reach(cell);
            return Dict{{"cell", cell},
                        {"name", stations_.name(cell)},
                        {"level", stations_.level(cell)},
                        {"platforms", listed(game_.built.platforms(cell), [](Cell one) { return one; })},
                        {"gives", reach.delivery},
                        {"gathers", reach.collection}};
        });
    });

    const auto with_station = [this](const Args& args, const auto& act) -> Value {
        const Cell station = args.cell("station");
        const Station* found = game_.built.station_at(station);
        if (found == nullptr || found->main) return refused(NO_STATION);
        return act(station);
    };
    api.action("upgrade_station", [this, with_station](const Args& args) {
        return with_station(args, [this](Cell station) -> Value {
            if (const auto why = unpaid(stations_.raise_price(station, era()), "station upgrades")) return *why;
            stations_.raise(station);
            for (const Cell cell : game_.built.station_cells(station)) game_.built.touch(cell);
            game_.tell([&](Module& part) { part.station_raised(station); });
            return done();
        });
    });
    api.action("add_storage", [this, with_station](const Args& args) {
        return with_station(args, [this](Cell station) -> Value {
            if (const auto why = unpaid(stations_.storage_price(station, era()), "station upgrades")) return *why;
            stations_.add_storage(station);
            return done();
        });
    });
    api.action("upgrade_shed", [this, with_station](const Args& args) {
        return with_station(args, [this](Cell station) -> Value {
            const Annex* shed = nullptr;
            if (const auto cell = game_.built.shed_of(station)) shed = game_.built.shed_at(*cell);
            if (shed == nullptr) return refused("The station has no engine shed.");
            if (const auto why = unpaid(stations_.raise_shed_price(shed->cell), "station upgrades")) return *why;
            Annex raised = *shed;
            ++raised.level;
            replace(raised);
            return done();
        });
    });
    api.action("put_up_facility", [this, with_station](const Args& args) {
        return with_station(args, [&](Cell station) -> Value {
            const Facility facility = named<Facility>(args.text("facility"));
            const FacilityRules& rules = rules_of(facility);
            if (rules.placed) return refused("It stands beside the station: pick a cell for it.");
            if (stations_.level(station) < rules.level)
                return refused("The station must be raised to level " + std::to_string(rules.level) + " first.");
            if (stations_.facilities(station).contains(facility))
                return refused("The station has " + name_of(facility) + " already.");
            const Annex* shed = nullptr;
            if (rules.by_shed) {
                if (const auto cell = game_.built.shed_of(station)) shed = game_.built.shed_at(*cell);
                if (shed == nullptr) return refused("It needs an engine shed at the station.");
            }
            const double price = facility_costs(facility);
            if (const auto why = unpaid(price, "facilities")) return *why;
            if (shed != nullptr) {
                Annex with = *shed;
                with.sand_tower = true;
                replace(with);
            } else {
                stations_.put_in(station, facility);
            }
            return done();
        });
    });
    api.action("close_facility", [this, with_station](const Args& args) {
        return with_station(args, [&](Cell station) -> Value {
            const Facility facility = named<Facility>(args.text("facility"));
            stations_.take_out(station, facility);
            const auto cell = game_.built.shed_of(station);
            const Annex* shed = cell ? game_.built.shed_at(*cell) : nullptr;
            if (rules_of(facility).by_shed && shed != nullptr && shed->sand_tower) {
                Annex without = *shed;
                without.sand_tower = false;
                replace(without);
            }
            return done();
        });
    });
}

void Works::replace(const Annex& shed) {
    game_.built.remove(*game_.built.annex_at(shed.cell));
    game_.built.build(shed);
}

}  // namespace rail
