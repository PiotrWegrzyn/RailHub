// What the map is drawn from: where everything built stands and which way every track runs.
#include <algorithm>
#include <cmath>
#include <cstdio>

#include "building.hpp"
#include "lines.hpp"
#include "spots.hpp"
#include "wires.hpp"

namespace rail {

namespace {

// The number a cell's lines have in common with every other cell whose track runs alike, so that one
// model of them does for all.
class Shape {
public:
    void add(double metres) { mix(static_cast<std::uint64_t>(std::llround(metres * 50))); }
    void mix(std::uint64_t one) { held_ = (held_ ^ one) * 0x100000001B3ull; }
    std::string text() const {
        char written[17];
        std::snprintf(written, sizeof written, "%016llx", static_cast<unsigned long long>(held_));
        return written;
    }

private:
    std::uint64_t held_ = 0xCBF29CE484222325ull;
};

// What stands across the rails where a piece ends: "" where track goes on or trains cross over to another
// platform there, and where several end at one point on all but the widest, the straightest of those.
std::string stop_across(const Constructions& built, const Grid& grid, const Stations& stations, const std::vector<Lanes>& here,
                        std::size_t which, std::size_t end, bool guideway) {
    const auto open_at = [](const Lanes& one, int point) {
        return (one.open[0] && one.piece.ends[0] == point) || (one.open[1] && one.piece.ends[1] == point);
    };
    const auto rank = [&](const Lanes& one) {
        return std::pair(-static_cast<int>(one.piece.width), grid.track_turn(one.piece.ends[0], one.piece.ends[1]));
    };
    const Track& piece = here[which].piece;
    const int point = piece.ends[end];
    if (!here[which].open[end]) return "";
    for (std::size_t other = 0; other < here.size(); ++other)
        if (other != which && open_at(here[other], point) && std::pair(rank(here[other]), other) < std::pair(rank(here[which]), which)) return "";
    const std::optional<Cell> main = built.main_station(piece.cell);
    const Cell beyond = grid.track_exit(piece.cell, point).cell;
    if (main && std::ranges::count(grid.neighbours(piece.cell), beyond) > 0 && built.main_station(beyond) == main) return "";
    if (guideway) return "guideway";
    constexpr int BENT_RAILS_FROM = 3;
    return main && stations.level(built.station_over(*main).value_or(*main)) >= BENT_RAILS_FROM ? "rails" : "sleepers";
}

Value lines_of(Lines& lines, const Constructions& built, const Land& land, const Stations& stations, Cell cell, bool guideways) {
    Shape shape;
    List pieces;
    const std::vector<Lanes> here = lines.at(cell);
    // How many tracks on rails the piers of a guideway have to stand clear of.
    int over = 0;
    if (guideways && !here.empty())
        for (const Lanes& below : Lines(built, land).at(cell)) over = std::max(over, static_cast<int>(below.piece.width));
    for (std::size_t which = 0; which < here.size(); ++which) {
        const Lanes& one = here[which];
        shape.mix(static_cast<std::uint64_t>(one.piece.width));
        shape.mix(one.open[0] ? 5 : 3);
        shape.mix(one.open[1] ? 5 : 3);
        shape.mix(static_cast<std::uint64_t>(one.piece.bed));
        List paths, stops, wired;
        for (std::size_t end = 0; end < 2; ++end) {
            const std::string stop = stop_across(built, land.grid(), stations, here, which, end, guideways);
            stops.push_back(stop);
            wired.push_back(one.piece.electric && lines.wired_on(one.piece, one.piece.ends[end]));
            shape.mix(stop.size());
            shape.mix(one.piece.electric ? wired.back().truth() ? 11 : 7 : 1);
        }
        for (const Path3& path : one.paths) {
            Floats spots;
            for (const Spot3& spot : path)
                for (const double part : {spot.x, spot.y, spot.up}) spots.push_back(static_cast<float>(part));
            for (const Spot3& spot : {path.front(), path[path.size() / 2], path.back()})
                for (const double part : {spot.x, spot.y, spot.up}) shape.add(part);
            paths.push_back(std::move(spots));
        }
        shape.mix(static_cast<std::uint64_t>(over));
        // On small squares a tunnel is many pieces long: a portal stands only at an end where the track beyond is
        // not in the rock too.
        List portals;
        if (land.grid().fine() > 1 && one.piece.bed == TrackBed::TUNNEL)
            for (const int end : one.piece.ends) {
                const Exit beyond = land.grid().track_exit(cell, end);
                bool on = false;
                for (const Track& next : built.track_at(beyond.cell)) on = on || (next.ends_at(beyond.point) && next.bed == TrackBed::TUNNEL);
                portals.push_back(!on);
            }
        pieces.push_back(Dict{{"ends", List{one.piece.ends[0], one.piece.ends[1]}},
                              {"width", static_cast<int>(one.piece.width)},
                              {"bed", name_of(one.piece.bed)},
                              {"electric", one.piece.electric},
                              {"wired_on", wired},
                              {"open", List{one.open[0], one.open[1]}},
                              {"stops", stops},
                              {"lifted", one.lifted},
                              {"over", over},
                              {"paths", paths}});
        if (!portals.empty()) pieces.back().dict().set("portals", std::move(portals));
    }
    if (pieces.empty()) return {};
    Dict found{{"cell", cell}, {"shape", shape.text()}, {"pieces", pieces}};
    // A small square of a railway on squares says where its middle lies, in cells of the map.
    if (land.grid().fine() > 1) {
        const Point middle = land.grid().centre(cell);
        found.set("x", middle.x);
        found.set("y", middle.y);
    }
    return found;
}

// A station, a platform or a facility in the cell, if there is one. A station of a railway on small squares stands
// where its trains stop, and says which small square that is.
Value stop_of(const Constructions& among, const Land& whole, const Stations& stations, Cell cell) {
    const Station* station = among.station_at(cell);
    const Annex* annex = among.annex_at(cell);
    if (station == nullptr && annex == nullptr) return {};
    const bool small = station != nullptr && station->stop.has_value();
    const Constructions& built = small ? among.rails() : among;
    const Land& land = small ? whole.rails() : whole;
    const Cell at = small ? *station->stop : cell;
    const Grid& grid = land.grid();
    const Point middle = grid.centre(at);
    Dict one = {{"what", station != nullptr ? "station" : "annex"}, {"cell", cell}, {"x", middle.x}, {"y", middle.y}};
    if (small) one.set("stop", at);
    if (station != nullptr) {
        const Cell main = station->main.value_or(cell);
        one.set("station", main);
        one.set("level", stations.level(main));
    } else {
        one.set("station", annex->station);
        one.set("facility", name_of(annex->facility));
        one.set("level", annex->level);
        one.set("sand_tower", annex->sand_tower);
    }
    if (built.is_stop(at)) {
        const Ends ends = built.station_ends(at);
        const Point a = grid.track_steps()[static_cast<std::size_t>(ends[0])];
        const Point b = grid.track_steps()[static_cast<std::size_t>(ends[1])];
        one.set("runs", std::atan2(b.y - a.y, b.x - a.x));
        double out = 0.0;
        for (const bool guideways : {false, true})
            for (const Lanes& lanes : Lines(built, land, guideways).at(at))
                for (const Path3& path : lanes.paths) {
                    const Spot3 spot = path[path.size() / 2];
                    out = std::max(out, std::hypot(spot.x, spot.y));
                }
        one.set("outermost", out);
    }
    return one;
}

// The ends of a line and the points it turns at: those along a straight stretch are left out.
Floats turning(const Path3& path) {
    constexpr double LEAST = 0.01;
    Floats found;
    const auto keep = [&](const Spot3& at) {
        for (const double part : {at.x, at.y, at.up}) found.push_back(static_cast<float>(part));
    };
    Spot3 last{};
    for (std::size_t i = 0; i < path.size(); ++i) {
        if (i > 0 && i + 1 < path.size()) {
            const Spot3 a = last, b = path[i], c = path[i + 1];
            const double turn = std::atan2(c.y - b.y, c.x - b.x) - std::atan2(b.y - a.y, b.x - a.x);
            const double climb = (c.up - b.up) / std::hypot(c.x - b.x, c.y - b.y) -
                                 (b.up - a.up) / std::hypot(b.x - a.x, b.y - a.y);
            if (std::abs(std::remainder(turn, 2 * M_PI)) < LEAST && std::abs(climb) < LEAST) continue;
        }
        keep(path[i]);
        last = path[i];
    }
    return found;
}

Value as_value(const Span& span) {
    Floats line;
    for (const Point& one : span.line)
        for (const double part : {one.x, one.y}) line.push_back(static_cast<float>(part));
    return Dict{{"cells", listed(span.cells, [](Cell cell) { return cell; })},
                {"bridge", name_of(span.piece.bridge)},
                {"width", static_cast<int>(span.piece.width)},
                {"flyover", span.flyover},
                {"high", span.high},
                {"line", line},
                {"level", span.level},
                {"level_to", span.level_to},
                {"foot_to", span.foot_to}};
}

}  // namespace

void Works::enter_drawn(Api& api) {
    const auto over = [this](const Args& args, const auto& add) {
        if (const Value* cells = args.find("cells"))
            for (const Value& one : cells->list()) add(one.cell());
        else
            for (const Cell cell : game_.built.cells()) add(cell);
    };
    api.question("standing", [this, over](const Args& args) -> Value {
        List found;
        over(args, [&](Cell cell) {
            for (const Spot& spot : spots(game_.built, game_.land, cell))
                found.push_back(Dict{{"what", "building"},
                                     {"cell", cell},
                                     {"kind", name_of(spot.building.kind)},
                                     {"x", spot.at.x},
                                     {"y", spot.at.y},
                                     {"facing", spot.facing},
                                     {"space", rules_of(spot.building.kind).space},
                                     {"lies", spot.layout},
                                     {"look", spot.look}});
            Value stop = stop_of(game_.built, game_.land, stations_, cell);
            if (!stop) return;
            if (game_.built.station_at(cell) != nullptr) stop.dict().set("name", stations_.name(stop["station"].cell()));
            found.push_back(std::move(stop));
        });
        return found;
    });
    // On squares the cells of these are the small squares the railway lies on.
    api.question("track_lines", [this](const Args& args) -> Value {
        const bool guideways = args.truth("guideways");
        const Constructions& rails = game_.built.rails();
        const Land& land = game_.land.rails();
        Lines lines(rails, land, guideways);
        List found;
        const auto add = [&](Cell cell) {
            if (Value one = lines_of(lines, rails, land, stations_, cell, guideways)) found.push_back(std::move(one));
        };
        if (const Value* cells = args.find("cells"))
            for (const Value& one : cells->list()) add(one.cell());
        else
            for (const Cell cell : rails.cells()) add(cell);
        return found;
    });
    // The small squares the railway changed in since a version of it ("versions" gives it as "rails"), or null when
    // that is too far back to know.
    api.question("rails_since", [this](const Args& args) -> Value {
        const auto changed = game_.built.rails().changed_since(args.integer("version"));
        if (!changed) return {};
        return listed(*changed, [](Cell cell) { return cell; });
    });
    api.question("bridges", [this](const Args&) -> Value {
        return listed(Lines(game_.built.rails(), game_.land.rails()).spans(), [](const Span& span) { return as_value(span); });
    });
    api.question("wires", [this](const Args&) -> Value {
        const Wires wires = wires_of(game_.built.rails(), game_.land.rails());
        const auto spot = [](const Spot3& at) {
            return Floats{static_cast<float>(at.x), static_cast<float>(at.y), static_cast<float>(at.up)};
        };
        return Dict{{"lines", listed(wires.lines,
                                     [](const Wires::Line& one) {
                                         return Dict{{"cell", one.piece.cell},
                                                     {"ends", List{one.piece.ends[0], one.piece.ends[1]}},
                                                     {"electric", one.piece.electric},
                                                     {"stops", List{one.stops[0], one.stops[1]}},
                                                     {"line", turning(one.middle)}};
                                     })},
                    {"gaps", listed(wires.gaps, [&](const Wires::Gap& one) {
                         return Dict{{"cell", one.piece.cell},
                                     {"ends", List{one.piece.ends[0], one.piece.ends[1]}},
                                     {"share", one.share},
                                     {"at", spot(one.at)}};
                     })}};
    });
}

void Works::enter_planned(Api& api) {
    api.question("planned", [this](const Args& args) -> Value {
        const std::optional<Planned> plan = planned(args);
        if (!plan) return {};
        const bool guideways = args.truth("maglev");
        const Constructions& rails = plan->built.rails();
        const Land& land = game_.land.rails();
        Lines lines(rails, land, guideways);
        List laid, standing;
        for (const Cell cell : plan->cells)
            if (Value one = lines_of(lines, rails, land, stations_, cell, guideways)) laid.push_back(std::move(one));
        for (const Cell cell : plan->stood)
            if (Value stop = stop_of(plan->built, game_.land, stations_, cell)) standing.push_back(std::move(stop));
        List bridges;
        for (const Span& span : lines.spans())
            if (std::any_of(span.cells.begin(), span.cells.end(), [&](Cell one) { return plan->cells.contains(one); }))
                bridges.push_back(as_value(span));
        return Dict{{"lines", laid}, {"guideways", guideways}, {"standing", standing}, {"bridges", bridges}};
    });
    // How far a station reaches, or one built in a cell would, cell by cell as in Civilization.
    api.question("reach", [this](const Args& args) -> Value {
        const Grid& grid = game_.land.grid();
        const Cell focus = args.cell("cell");
        std::map<Cell, std::set<Cell>> owners;
        const auto hand_out = [&](Cell station, int steps) {
            std::vector<Cell> own = game_.built.station_cells(station);
            if (own.empty()) own.push_back(station);
            for (const Cell from : own)
                for (const Near& near : grid.within(from, steps)) owners[near.cell].insert(station);
            return own;
        };
        const bool stands = game_.built.station_at(focus) != nullptr;
        const Reach reach = stands ? stations_.reach(focus) : Stations::reach_at(1);
        const std::vector<Cell> own = hand_out(focus, reach.delivery);
        List places = listed(own, [](Cell one) { return one; });
        if (args.truth("all"))
            for (const Cell station : game_.built.stations())
                if (station != focus)
                    for (const Cell one : hand_out(station, stations_.reach(station).delivery)) places.push_back(one);
        List mine, shared, others, gathers, ring;
        for (const auto& [cell, by] : owners) (by.size() > 1 ? shared : by.contains(focus) ? mine : others).push_back(cell);
        std::set<Cell> gathered;
        for (const Cell from : own)
            for (const Near& near : grid.within(from, reach.collection))
                if (gathered.insert(near.cell).second) {
                    ring.push_back(near.cell);
                    if (!owners.contains(near.cell)) gathers.push_back(near.cell);
                }
        return Dict{{"hands_out", mine}, {"shared", shared}, {"others", others},
                    {"gathers", gathers}, {"ring", ring},     {"stations", places}};
    });
}

}  // namespace rail
