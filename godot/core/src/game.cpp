#include "game.hpp"

#include <algorithm>
#include <cmath>
#include <unordered_map>

namespace rail {

namespace {

// For every corner of every cell, up to three other cells that share it, -1 where there are fewer.
Ints corner_mates(const Grid& grid) {
    constexpr std::size_t MATES = 3;
    std::unordered_map<std::uint64_t, std::vector<std::int32_t>> meeting;
    std::vector<std::uint64_t> keys;
    for (int i = 0; i < grid.count(); ++i)
        for (const Point& corner : grid.corners(grid.cell(i))) {
            const auto x = static_cast<std::uint64_t>(std::llround(corner.x * 1000) + 100000);
            const auto y = static_cast<std::uint64_t>(std::llround(corner.y * 100) + 100000);
            keys.push_back(x << 32 | y);
            meeting[keys.back()].push_back(i);
        }
    const std::size_t sides = keys.size() / static_cast<std::size_t>(std::max(1, grid.count()));
    Ints found(keys.size() * MATES, -1);
    for (std::size_t at = 0; at < keys.size(); ++at) {
        std::size_t mate = 0;
        for (const std::int32_t cell : meeting[keys[at]])
            if (cell != static_cast<std::int32_t>(at / sides) && mate < MATES) found[at * MATES + mate++] = cell;
    }
    return found;
}

// For every edge of every cell, from each corner to the next, the cell across it, -1 for none.
Ints edge_mates(const Grid& grid) {
    Ints found;
    for (int i = 0; i < grid.count(); ++i) {
        const Point middle = grid.centre(grid.cell(i));
        const std::vector<Point> corners = grid.corners(grid.cell(i));
        for (std::size_t k = 0; k < corners.size(); ++k) {
            const Point& a = corners[k];
            const Point& b = corners[(k + 1) % corners.size()];
            const Cell across = grid.cell_at(a.x + b.x - middle.x, a.y + b.y - middle.y);
            found.push_back(grid.contains(across) ? grid.flat(across) : -1);
        }
    }
    return found;
}

}  // namespace

Game::Game(const Value& start)
    : title(start["title"].text()), land(start["land"]), built(land, start["built"]), clock(start["clock"]) {
    if (const Value* waiting = start.find("waiting"))
        for (const Value& month : waiting->list()) due_.push_back(static_cast<int>(month.integer()));
    enter();
    add_modules(*this);
    for (const auto& module : modules_) module->load(start.dict());
    for (const auto& module : modules_) module->enter(api);
}

Game::~Game() {
    while (!modules_.empty()) modules_.pop_back();
}

std::size_t Game::next_kind() {
    static std::size_t known = 0;
    return known++;
}

Value Game::save() const {
    Dict start = {{"title", title}, {"land", land.start()}, {"built", built.start()}, {"clock", clock.start()}};
    start.set("waiting", listed(due_, [](int month) { return month; }));
    for (const auto& module : modules_) module->save(start);
    return start;
}

void Game::advance(double seconds) {
    begin_due();
    if (waiting() || std::any_of(modules_.begin(), modules_.end(), [](const auto& one) { return one->holds(); })) return;
    const double months = clock.months_in(seconds);
    if (months <= 0) return;
    for (const auto& module : modules_) module->roll(months);
    const int before = clock.months;
    const int turned = clock.advance(seconds);
    for (int i = 1; i <= turned; ++i) due_.push_back(before + i);
    begin_due();
}

void Game::roll(double months) {
    for (const auto& module : modules_) module->roll(months);
}

void Game::play_months(int months, int frames) {
    clock.seconds = 0.0;
    begin_due(false);
    for (int i = 0; i < months; ++i) {
        for (int frame = 0; frame < frames; ++frame) roll(1.0 / frames);
        due_.push_back(++clock.months);
        begin_due(false);
    }
}

void Game::begin_due(bool asking) {
    while (!due_.empty()) {
        const int months = due_.front();
        const Turn turn = {months, clock.year_of(months), months % 12};
        if (asking && std::any_of(modules_.begin(), modules_.end(), [&](const auto& one) { return one->waits(turn); })) return;
        due_.erase(due_.begin());
        for (const auto& module : modules_) module->month(turn);
    }
}

// The questions about the land, what is built and the clock.
void Game::enter() {
    api.question("game", [this](const Args&) -> Value {
        return Dict{{"title", title},
                    {"date", clock.date()},
                    {"day", clock.day()},
                    {"month", clock.month()},
                    {"year", clock.year()},
                    {"months", clock.months},
                    {"speed", clock.speed},
                    {"speeds", listed(speeds(), [](int one) { return one; })},
                    {"paused", clock.paused},
                    {"waiting", waiting()}};
    });
    api.question("versions", [this](const Args&) -> Value {
        return Dict{{"land", land.version},
                    {"built", built.version()},
                    {"railway", built.railway_version()},
                    {"months", clock.months - static_cast<int>(due_.size())}};
    });
    // The whole land for drawing it. Centres are x and y of every cell in cell units, row by row;
    // corners, edge normals, track points and the steps to the cells beyond them are from a cell's
    // centre.
    api.question("land", [this](const Args&) -> Value {
        const Grid& grid = land.grid();
        Floats centres;
        for (int i = 0; i < grid.count(); ++i) {
            const Point at = grid.centre(grid.cell(i));
            centres.push_back(static_cast<float>(at.x));
            centres.push_back(static_cast<float>(at.y));
        }
        const auto flat = [](const std::vector<Point>& points, Point from) {
            Floats found;
            for (const Point& one : points) {
                found.push_back(static_cast<float>(one.x - from.x));
                found.push_back(static_cast<float>(one.y - from.y));
            }
            return found;
        };
        const Cell any = {0, 0};
        Dict found = land.start().dict();
        found.set("size", List{grid.size().x, grid.size().y});
        found.set("centres", std::move(centres));
        found.set("corners", flat(grid.corners(any), grid.centre(any)));
        found.set("corner_mates", corner_mates(grid));
        found.set("edge_mates", edge_mates(grid));
        found.set("edge_normals", flat(grid.edge_normals(), {}));
        found.set("track_points", flat(grid.track_points(), {}));
        found.set("track_steps", flat(grid.track_steps(), {}));
        found.set("track_ends", listed(grid.track_ends(), [](int one) { return one; }));
        return found;
    });
    api.question("cell_at", [this](const Args& args) -> Value {
        const Cell cell = land.grid().cell_at(args.real("x"), args.real("y"));
        return land.grid().contains(cell) ? Value(cell) : Value();
    });
    api.question("around", [this](const Args& args) -> Value {
        return listed(land.grid().within(args.cell("cell"), args.integer("steps")), [](const Near& near) {
            return Dict{{"cell", near.cell}, {"away", near.away}};
        });
    });
    api.question("ground", [this](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        const Ground ground = land.ground(cell);
        return Dict{{"terrain", name_of(ground.terrain)},
                    {"vegetation", name_of(ground.vegetation)},
                    {"temperature", name_of(ground.temperature)},
                    {"height_m", ground.height_m},
                    {"relief", name_of(ground.relief)},
                    {"stream", ground.stream},
                    {"locked", land.is_locked(cell)}};
    });
    // What stands in some cells, or on all of the map.
    api.question("built", [this](const Args& args) -> Value {
        List found;
        const auto add = [&](Cell cell) {
            for (const Construction& one : built.at(cell)) found.push_back(as_value(one));
        };
        if (const Value* cells = args.find("cells"))
            for (const Value& one : cells->list()) add(one.cell());
        else if (args.has("cell"))
            add(args.cell("cell"));
        else
            for (const Cell cell : built.cells()) add(cell);
        return found;
    });
    // The cells something was built or removed in since a version ("versions"), or null when that is
    // too far back to know and everything has to be looked at again.
    api.question("built_since", [this](const Args& args) -> Value {
        const auto changed = built.changed_since(args.integer("version"));
        if (!changed) return {};
        return listed(*changed, [](Cell cell) { return cell; });
    });
    // Why each of these things, written as "built" gives them, can't be built as they are, or null.
    api.question("why_not", [this](const Args& args) -> Value {
        return listed(args["things"].list(), [this](const Value& one) -> Value {
            const Problem problem = built.why_not(as_construction(one["cell"].cell(), one));
            return problem ? Value(*problem) : Value();
        });
    });
    api.action("pause", [this](const Args& args) -> Value {
        clock.paused = args.truth("paused", !clock.paused);
        return done();
    });
    api.action("speed", [this](const Args& args) -> Value {
        const int speed = args.integer("speed");
        if (std::find(speeds().begin(), speeds().end(), speed) == speeds().end())
            return refused("The game doesn't run at that speed");
        clock.speed = speed;
        return done();
    });
}

}  // namespace rail
