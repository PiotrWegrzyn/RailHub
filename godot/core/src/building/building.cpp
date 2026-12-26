#include "building.hpp"

#include <chrono>
#include <cstdio>
#include <limits>

#include "../money/boards.hpp"
#include "../money/money.hpp"
#include "../money/prices.hpp"
#include "../tables.hpp"
#include "../words.hpp"
#include "sites.hpp"

namespace rail {

std::string bridge_opened_from(Bridge bridge) {
    const Value* opened = table("tiles", "BRIDGES_OPENED_BY").find(name_of(bridge));
    if (opened == nullptr) return "";
    return (*opened)[1].text() + " " + (*opened)[0].text() + " " + std::to_string((*opened)[2].integer());
}

Works::Works(Game& game)
    : game_(game), stations_(game.land, game.built), shares_(game.built), lots_(game.land),
      room_(game.built, game.land, shares_) {}

void Works::load(const Dict& start) {
    if (const Value* lots = start.find("lots")) lots_.load(*lots);
    const Value* read = start.find("building");
    if (read == nullptr) return;
    stations_.load(*read);
    shares_.load((*read)["shares"]);
    anger_ = static_cast<int>((*read)["anger"].integer());
}

void Works::save(Dict& start) const {
    Dict found = stations_.start().dict();
    found.set("anger", anger_);
    found.set("shares", shares_.start());
    start.set("building", std::move(found));
    start.set("lots", lots_.start());
}

void Works::enter(Api& api) {
    enter_stations(api);
    enter_building(api);
    enter_drawn(api);
    enter_planned(api);
    enter_takers(api);
    enter_land(api);
}

int Works::era() const { return game_.module<Boards>().era(); }

double Works::facility_costs(Facility facility) const {
    return facility_price(facility, game_.module<Boards>().market_price(rules_of(facility).good));
}

// Every few years people's anger cools, and the player is told.
void Works::month(const Turn& turn) {
    news_.clear();
    if (!turn.new_year() || cooling_year(turn.year) != turn.year || cooled(anger_) == anger_) return;
    const int before = anger_;
    anger_ = cooled(anger_);
    char dearer[32];
    std::snprintf(dearer, sizeof dearer, "%g", surcharge(anger_));
    news_.emplace_back("Tempers cool",
                       "People are less angry with the company for moving their buildings: anger falls from " +
                           std::to_string(before) + " to " + std::to_string(anger_) +
                           ". Moving a building aside now costs " + dearer +
                           " times its price; anger cools again on 1 January " +
                           std::to_string(cooling_year(turn.year + 1)) + ".");
}

Quote Works::leaving(double price, double site, const Buildings& buildings) const {
    Quote found;
    found.price = price;
    found.site = site;
    found.moved = static_cast<int>(buildings.size());
    found.angering = static_cast<int>(strangers(buildings, shares_).size());
    found.leaving = buildings;
    return found;
}

std::string Works::angered(const Quote& quote, std::string_view done) {
    static const int each = static_cast<int>(table("anger", "ANGER_PER_BUILDING").integer());
    if (quote.angering == 0) return "";
    anger_ += each * quote.angering;
    return " " + std::to_string(quote.angering) + (quote.angering == 1 ? " building " : " buildings ") +
           std::string(done) + "; anger with the company is " + std::to_string(anger_) + ".";
}

Quote Works::platform_quote(Cell cell) const {
    Quote found;
    if (apart()) {
        found.problem = "on squares a station has no platforms beside it yet";
        return found;
    }
    if (const Problem problem = station_problem(game_.built, game_.land, cell)) {
        found.problem = *problem;
        return found;
    }
    const Buildings site = station_site(game_.built, cell).value_or(Buildings());
    const double price = leaving_price(site, anger_, shares_);
    return leaving(price, price, site);
}

Ends Works::station_lies(Cell cell) const {
    return station_way(game_.built.rails(), game_.land.rails().grid(), cell);
}

Quote Works::station_quote(Cell cell, std::optional<Ends> ends, std::optional<Cell> moving) const {
    Quote found;
    if (apart()) {
        const Ends way = ends.value_or(station_lies(cell));
        if (const Problem problem = stop_problem(game_.built, game_.land, cell, way, moving)) {
            found.problem = *problem;
            return found;
        }
        const Buildings site = stop_site(game_.built, cell, way).value_or(Buildings());
        const double price = leaving_price(site, anger_, shares_);
        found = leaving(price, price, site);
    } else {
        found = platform_quote(cell);
    }
    if (found.price) *found.price += station_price(era());
    return found;
}

Quote Works::facility_quote(Cell station, Facility facility, Cell cell) const {
    Quote found;
    if (apart() && facility == Facility::ENGINE_SHED) {
        found.problem = "on squares there are no engine sheds yet";
        return found;
    }
    if (const Problem problem =
            facility_problem(game_.built, game_.land, stations_.level(station), station, facility, cell)) {
        found.problem = *problem;
        return found;
    }
    const Buildings site = facility_site(game_.built, cell, facility);
    const double price = leaving_price(site, anger_, shares_);
    return leaving(price, price, site);
}

Quote Works::track_quote(const Route& route) const {
    const Constructions& rails = game_.built.rails();
    Quote found = leaving(route_price(rails, game_.land.rails(), route, anger_, shares_), 0.0, in_the_way(rails, route));
    std::set<Cell> cells;
    for (const Route::Piece& one : route.changes(rails)) cells.insert(one.track.cell);
    // Counted in cells of the map: seven small squares of track are one cell of it.
    const int fine = game_.land.rails().grid().fine();
    found.cells = (static_cast<int>(cells.size()) + fine - 1) / fine;
    return found;
}

std::vector<Track> Works::track_cleared(std::optional<Cell> small) const {
    if (!small || !game_.land.rails().grid().contains(*small)) return {};
    return game_.built.rails().track_at(*small);
}

std::optional<Cell> Works::station_cleared(Cell cell, BulldozeFilter only, std::optional<Cell> small) const {
    const Station* station = game_.built.station_at(cell);
    if (only == BulldozeFilter::TRACKS || station == nullptr || !station->stop) return std::nullopt;
    if (!small) return cell;
    const Constructions& rails = game_.built.rails();
    const std::vector<Cell> under = rails.platform_squares(*station->stop, rails.station_ends(*station->stop));
    return std::ranges::find(under, *small) == under.end() ? std::nullopt : std::optional(cell);
}

Quote Works::clearing_quote(Cell cell, BulldozeFilter only, std::optional<Cell> small) const {
    if (apart()) {
        // Buildings go by the cell, the railway by the small square pointed at.
        static const double share = table("demolition", "TRACK_REMOVAL_SHARE").real(),
                            station_removal = table("demolition", "STATION_REMOVAL").real(),
                            factor = table("demolition", "BULLDOZE_FACTOR").real();
        // Pointed at a small square of the railway it takes that alone, and what stands in the cell only elsewhere.
        const std::optional<Cell> station = station_cleared(cell, only, small);
        const std::vector<Track> track = station ? std::vector<Track>() : track_cleared(small);
        const bool rest = only == BulldozeFilter::EVERYTHING && !station && track.empty();
        Buildings buildings;
        if (rest)
            for (const Construction& one : bulldozed(game_.built, cell, only))
                if (const auto* building = std::get_if<Building>(&one)) buildings.push_back(*building);
        const bool annex = rest && game_.built.annex_at(cell) != nullptr;
        if (buildings.empty() && !station && track.empty() && !annex) {
            Quote found;
            found.problem = only == BulldozeFilter::EVERYTHING ? "Nothing here can be cleared."
                            : small && game_.built.rails().is_stop(*small) ? "No track to take up here: the station keeps its own."
                                                                           : "No track to take up here.";
            return found;
        }
        const Land& fine = game_.land.rails();
        double total = factor * leaving_price(buildings, anger_, shares_);
        if (station) total += station_removal;
        if (annex) total += table("demolition", "FACILITY_REMOVAL").real();
        for (const Track& piece : track) total += track_price(piece, fine.ground(piece.cell), fine.grid().fine()) * share;
        return leaving(total, 0.0, buildings);
    }
    const std::optional<double> price = bulldoze_price(game_.built, game_.land, cell, anger_, shares_, only);
    if (!price) {
        Quote found;
        if (only == BulldozeFilter::EVERYTHING)
            found.problem = "Nothing here can be cleared.";
        else if (game_.built.station_at(cell) != nullptr)
            found.problem = "No track to take up here: the station keeps its own.";
        else if (game_.built.shed_at(cell) != nullptr)
            found.problem = "No track to take up here: the engine shed keeps its own.";
        else
            found.problem = "No track to take up here.";
        return found;
    }
    Buildings buildings;
    for (const Construction& one : bulldozed(game_.built, cell, only))
        if (const auto* building = std::get_if<Building>(&one)) buildings.push_back(*building);
    return leaving(*price, 0.0, buildings);
}

bool Works::plan_on(Cell start, Cell end, TrackWish wish, double ms) {
    using Clock = std::chrono::steady_clock;
    const Clock::time_point began = Clock::now();
    const Land& land = game_.land.rails();
    const Constructions& rails = game_.built.rails();
    if (planner_grid_ != &land.grid()) {
        looking_.reset();
        looked_for_.reset();
        planner_ = std::make_unique<Planner>(land, rails);
        planner_grid_ = &land.grid();
    }
    wish.open.clear();
    for (const Bridge one : all_of<Bridge>())
        if (game_.module<Boards>().bridge_open(one)) wish.open.push_back(one);
    const Found wanted = {start, end, wish, game_.built.version() + (apart() ? rails.version() : 0), game_.land.version};
    if (looked_for_ != wanted) {
        looked_for_ = wanted;
        looking_ = planner_->plan(start, end, wish);
    }
    if (!looking_) return true;
    while (looking_->step())
        if (std::chrono::duration<double, std::milli>(Clock::now() - began).count() >= ms) return false;
    found_ = looking_->finish();
    looking_.reset();
    return true;
}

std::optional<Route> Works::plan(Cell start, Cell end, TrackWish wish) {
    plan_on(start, end, std::move(wish), std::numeric_limits<double>::infinity());
    return found_;
}

void Works::pay_for_station(double site) {
    Money& money = game_.module<Money>();
    money.spend(station_price(era()), "stations");
    if (site != 0.0) money.spend(site, "demolition");
}

Dict Works::build_station(Cell cell, std::optional<Ends> ends) {
    const Quote quote = station_quote(cell, ends);
    if (!quote.price) return refused("A station can't go there: " + quote.problem + ".");
    if (const Problem short_of = game_.module<Money>().short_of(*quote.price, "This station")) return refused(*short_of);
    Cell station = cell;
    if (apart()) {
        const auto home = build_stop(game_.built, game_.land, room_, cell, ends.value_or(station_lies(cell)));
        if (!home) return refused("A station can't go there.");
        station = *home;
    } else if (!rail::build_station(game_.built, game_.land, room_, cell, ends)) {
        return refused("A station can't go there.");
    }
    pay_for_station(quote.site);
    game_.tell([&](Module& part) { part.station_built(station); });
    Dict told = done("Station built for " + dollars(*quote.price) + "." + angered(quote));
    // On small squares the station is known by another cell than the one it was put on.
    if (apart()) told.set("station", station);
    return told;
}

Dict Works::move_station(Cell from, Cell to, std::optional<Ends> ends) {
    const Quote quote = station_quote(to, ends, from);
    if (!quote.price) return refused("The station can't go there: " + quote.problem + ".");
    if (const Problem short_of = game_.module<Money>().short_of(*quote.price, "Moving it there"))
        return refused(*short_of);
    Cell station = to;
    if (apart()) {
        const auto home = move_stop(game_.built, game_.land, room_, from, to, ends.value_or(station_lies(to)));
        if (!home) return refused("The station can't go there.");
        station = *home;
    } else if (!rail::move_station(game_.built, game_.land, room_, from, to, ends)) {
        return refused("The station can't go there.");
    }
    pay_for_station(quote.site);
    if (station != from) game_.tell([&](Module& part) { part.station_moved(from, station); });
    Dict told = done("Station moved for " + dollars(*quote.price) + "." + angered(quote));
    if (apart()) told.set("station", station);
    return told;
}

Dict Works::add_platform(Cell station, Cell cell, std::optional<Ends> ends) {
    static const int from = static_cast<int>(table("railway", "PLATFORM_LEVEL").integer()),
                     reach = static_cast<int>(table("railway", "PLATFORM_REACH").integer());
    if (stations_.platforms_left(station) <= 0) {
        std::vector<std::string> levels;
        for (int level = from; level <= Stations::most_level(); ++level) levels.push_back(std::to_string(level));
        return refused("Raise the station to level " + either(levels) + " for another platform.");
    }
    const Quote quote = platform_quote(cell);
    if (!quote.price) return refused("A platform can't go there.");
    Money& money = game_.module<Money>();
    if (const Problem short_of = money.short_of(*quote.price, "Clearing it")) return refused(*short_of);
    const Station* main = game_.built.station_at(station);
    if (main == nullptr || main->main || !in_platform_reach(game_.land.grid(), station, cell) ||
        !rail::build_station(game_.built, game_.land, room_, cell, ends, station))
        return refused("A platform goes in a free cell up to " + std::to_string(reach) + " cells from the station.");
    if (*quote.price != 0.0) money.spend(*quote.price, "demolition");
    return done("Platform added" + (*quote.price != 0.0 ? " for " + dollars(*quote.price) : "") + "." + angered(quote));
}

Dict Works::add_facility(Cell station, Facility facility, Cell cell, std::optional<Ends> ends) {
    std::string name = name_of(facility);
    name[0] = static_cast<char>(name[0] - 'a' + 'A');
    const Quote quote = facility_quote(station, facility, cell);
    if (!quote.price) return refused(name + " can't go there: " + quote.problem + ".");
    const double bought = facility_costs(facility), price = bought + *quote.price;
    Money& money = game_.module<Money>();
    if (const Problem short_of = money.short_of(price, "Putting it up")) return refused(*short_of);
    if (ends && game_.built.way_problem(*ends)) return refused(name + " can't go there.");
    rail::add_facility(game_.built, game_.land.grid(), room_, station, facility, cell, ends);
    money.spend(bought, "facilities");
    if (*quote.price != 0.0) money.spend(*quote.price, "demolition");
    return done(name + " put up for " + dollars(price) + "." + angered(quote));
}

Dict Works::lay_track(Cell start, Cell end, const TrackWish& wish) {
    const Boards& boards = game_.module<Boards>();
    if (wish.maglev && !boards.maglev_open()) return refused("Maglev track needs a maglev engine on sale.");
    if (wish.electric && !boards.electric_open()) return refused("Electric track needs an electric engine on sale.");
    const bool quadruple = wish.width == TrackWidth::QUADRUPLE;
    if (wish.maglev && quadruple) return refused("A maglev guideway is single or double.");
    if (quadruple && !boards.quadruple_open())
        return refused("Quadruple track comes with era " + std::to_string(table("railway", "QUADRUPLE_ERA").integer()) +
                       ".");
    if (wish.bridge && !boards.bridge_open(*wish.bridge))
        return refused("A " + bridge_kind(*wish.bridge).name + " bridge comes with " + bridge_opened_from(*wish.bridge) +
                       ".");
    const std::optional<Route> route = plan(start, end, wish);
    if (!route) return refused("No way for track to get there.");
    const std::size_t laid = route->changes(game_.built.rails()).size();
    const Quote quote = track_quote(*route);
    Money& money = game_.module<Money>();
    if (const Problem short_of = money.short_of(*quote.price, "This track")) return refused(*short_of);
    lay_route(game_.built.rails(), room_, *route);
    money.spend(*quote.price, "track");
    const std::string message = laid > 0 ? "Laid " + std::to_string(laid) + " pieces of track for " +
                                               dollars(*quote.price) + "."
                                         : "That track is laid already.";
    return done(message + angered(quote));
}

Dict Works::bulldoze(Cell cell, BulldozeFilter only, std::optional<Cell> small) {
    const Quote quote = clearing_quote(cell, only, small);
    if (!quote.price) return refused(quote.problem);
    Money& money = game_.module<Money>();
    if (const Problem short_of = money.short_of(*quote.price, "Clearing this")) return refused(*short_of);
    if (apart()) {
        Constructions& rails = game_.built.rails();
        const std::optional<Cell> station = station_cleared(cell, only, small);
        const std::vector<Track> track = station ? std::vector<Track>() : track_cleared(small);
        if (only == BulldozeFilter::EVERYTHING && !station && track.empty())
            for (const Construction& one : bulldozed(game_.built, cell, only)) {
                if (std::holds_alternative<Station>(one)) continue;
                if (const auto* building = std::get_if<Building>(&one)) shares_.lose(cell, building->kind, 1);
                game_.built.remove(one);
            }
        if (station) {
            remove_added(game_.built, *station);
            remove_stop(game_.built, *station);
            game_.tell([&](Module& part) { part.station_gone(*station); });
        }
        for (const Track& piece : track) rails.remove(piece);
        if (!track.empty()) remove_dead_branches(rails, rails.land().grid(), *small);
        money.spend(*quote.price, "demolition");
        return done((only == BulldozeFilter::TRACKS ? "Track taken up for " : "Cleared for ") + dollars(*quote.price) + "." +
                    angered(quote, "taken down"));
    }
    const std::vector<Construction> going = bulldozed(game_.built, cell, only);
    bool railway = false;
    std::vector<Cell> gone;
    for (const Construction& one : going) {
        if (const auto* building = std::get_if<Building>(&one)) shares_.lose(cell, building->kind, 1);
        if (const auto* station = std::get_if<Station>(&one); station && !station->main) {
            remove_added(game_.built, cell);
            gone.push_back(cell);
        }
        railway |= std::holds_alternative<Station>(one) || std::holds_alternative<Track>(one);
        game_.built.remove(one);
    }
    if (railway) remove_dead_branches(game_.built, game_.land.grid(), cell);
    for (const Cell station : gone) game_.tell([&](Module& part) { part.station_gone(station); });
    money.spend(*quote.price, "demolition");
    return done((only == BulldozeFilter::TRACKS ? "Track taken up for " : "Cleared for ") + dollars(*quote.price) + "." +
                angered(quote, "taken down"));
}

}  // namespace rail
