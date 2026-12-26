// What the map would be once the player clicks (Works::planned).
#include "building.hpp"
#include "sites.hpp"

namespace rail {

namespace {

void clear(Constructions& built, const Buildings& leaving) {
    for (const Building& one : leaving) built.remove(one);
}

void take_up_track(Constructions& built, Cell cell) {
    for (const Track& piece : built.track_at(cell)) built.remove(piece);
}

void turn(Constructions& built, Cell cell, Ends ends) {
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
}

}  // namespace

std::optional<Works::Planned> Works::planned(const Args& args) {
    const std::string& what = args.text("what");
    if (what == "track") {
        const std::optional<Route> route = plan(args.cell("from"), args.cell("to"), wish_of(args));
        if (!route) return std::nullopt;
        Planned found = {game_.built, {}, {}};
        Constructions& rails = found.built.rails();
        for (const auto& [cell, ends] : route->turns) {
            if (rails.station_ends(cell) == ends) continue;
            turn(rails, cell, ends);
            found.cells.insert(cell);
        }
        clear(found.built, in_the_way(game_.built.rails(), *route));
        for (const auto& [piece, old] : route->changes(game_.built.rails())) {
            if (old && stands(rails, *old)) rails.remove(*old);
            if (rails.why_not(piece)) continue;
            rails.build(piece);
            found.cells.insert(piece.cell);
        }
        if (!apart()) found.stood = found.cells;
        return found;
    }
    const Cell cell = args.cell("cell");
    const std::optional<Ends> given = ends_of(args);
    if (given && game_.built.rails().way_problem(*given)) return std::nullopt;
    const Ends ends = given ? *given : station_lies(cell);
    if (apart() && what == "station") {
        // On small squares: the station with the track under its platform, in place of the one that moves.
        const std::optional<Cell> moving = args.has("station") ? std::optional(args.cell("station")) : std::nullopt;
        if (stop_problem(game_.built, game_.land, cell, ends, moving)) return std::nullopt;
        Planned found = {game_.built, {}, {}};
        if (moving) {
            if (const auto stop = found.built.stop_of(*moving)) found.cells.insert(*stop);
            remove_stop(found.built, *moving);
            found.stood.insert(*moving);
        }
        clear(found.built, stop_site(found.built, cell, ends).value_or(Buildings()));
        Shares shares = shares_;
        Room room(found.built, game_.land, shares);
        const std::optional<Cell> home = build_stop(found.built, game_.land, room, cell, ends);
        if (!home) return std::nullopt;
        found.stood.insert(*home);
        for (const Cell one : found.built.rails().platform_squares(cell, ends)) found.cells.insert(one);
        return found;
    }
    if (apart() && what != "facility") return std::nullopt;
    if (what == "facility") {
        const Facility facility = named<Facility>(args.text("facility"));
        if (!facility_quote(args.cell("station"), facility, cell).price) return std::nullopt;
        Planned found = {game_.built, {cell}, {cell}};
        if (apart()) found.cells.clear();
        clear(found.built, facility_site(game_.built, cell, facility));
        Annex annex;
        annex.cell = cell;
        annex.facility = facility;
        annex.station = args.cell("station");
        if (facility == Facility::ENGINE_SHED) {
            annex.ends = ends;
            take_up_track(found.built, cell);
        }
        found.built.build(annex);
        return found;
    }
    if (station_problem(game_.built, game_.land, cell)) return std::nullopt;
    Planned found = {game_.built, {cell}, {cell}};
    clear(found.built, station_site(game_.built, cell).value_or(Buildings()));
    take_up_track(found.built, cell);
    Station station = {cell, ends, std::nullopt, std::nullopt};
    if (what == "platform") station.main = args.cell("station");
    found.built.build(station);
    return found;
}

}  // namespace rail
