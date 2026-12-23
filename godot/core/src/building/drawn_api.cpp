// What the map is drawn from: where everything built stands and which way every track runs.
#include <cmath>
#include <cstdio>

#include "building.hpp"
#include "lines.hpp"
#include "spots.hpp"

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

Value lines_of(Lines& lines, Cell cell) {
    Shape shape;
    List pieces;
    for (const Lanes& one : lines.at(cell)) {
        shape.mix(static_cast<std::uint64_t>(one.piece.width));
        shape.mix(one.open[0] ? 5 : 3);
        shape.mix(one.open[1] ? 5 : 3);
        shape.mix(static_cast<std::uint64_t>(one.piece.bed));
        List paths;
        for (const Path3& path : one.paths) {
            Floats spots;
            for (const Spot3& spot : path)
                for (const double part : {spot.x, spot.y, spot.up}) spots.push_back(static_cast<float>(part));
            for (const Spot3& spot : {path.front(), path[path.size() / 2], path.back()})
                for (const double part : {spot.x, spot.y, spot.up}) shape.add(part);
            paths.push_back(std::move(spots));
        }
        pieces.push_back(Dict{{"ends", List{one.piece.ends[0], one.piece.ends[1]}},
                              {"width", static_cast<int>(one.piece.width)},
                              {"bed", name_of(one.piece.bed)},
                              {"electric", one.piece.electric},
                              {"open", List{one.open[0], one.open[1]}},
                              {"lifted", one.lifted},
                              {"paths", paths}});
    }
    if (pieces.empty()) return {};
    return Dict{{"cell", cell}, {"shape", shape.text()}, {"pieces", pieces}};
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
            const Station* station = game_.built.station_at(cell);
            const Annex* annex = game_.built.annex_at(cell);
            if (station == nullptr && annex == nullptr) return;
            const Point middle = game_.land.grid().centre(cell);
            Dict one = {{"what", station != nullptr ? "station" : "annex"}, {"cell", cell}, {"x", middle.x}, {"y", middle.y}};
            if (station != nullptr) {
                const Cell main = station->main.value_or(cell);
                one.set("station", main);
                one.set("level", stations_.level(main));
                one.set("name", stations_.name(main));
            } else {
                one.set("station", annex->station);
                one.set("facility", name_of(annex->facility));
                one.set("level", annex->level);
            }
            if (game_.built.is_stop(cell)) {
                const Grid& grid = game_.land.grid();
                const Ends ends = game_.built.station_ends(cell);
                const Point a = grid.track_steps()[static_cast<std::size_t>(ends[0])];
                const Point b = grid.track_steps()[static_cast<std::size_t>(ends[1])];
                one.set("runs", std::atan2(b.y - a.y, b.x - a.x));
                double out = 0.0;
                for (const Lanes& lanes : Lines(game_.built, game_.land).at(cell))
                    for (const Path3& path : lanes.paths) {
                        const Spot3 spot = path[path.size() / 2];
                        out = std::max(out, std::hypot(spot.x, spot.y));
                    }
                one.set("outermost", out);
            }
            found.push_back(std::move(one));
        });
        return found;
    });
    api.question("track_lines", [this, over](const Args& args) -> Value {
        Lines lines(game_.built, game_.land, args.truth("guideways"));
        List found;
        over(args, [&](Cell cell) {
            if (Value one = lines_of(lines, cell)) found.push_back(std::move(one));
        });
        return found;
    });
    api.question("bridges", [this](const Args&) -> Value {
        return listed(Lines(game_.built, game_.land).spans(), [](const Span& span) {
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
        });
    });
}

}  // namespace rail
