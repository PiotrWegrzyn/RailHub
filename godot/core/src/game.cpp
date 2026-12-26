#include "game.hpp"

#include <algorithm>

#include "land_drawn.hpp"

namespace rail {

Game::Game(const Value& start) : Game(start, nullptr) {}

Game::Game(const Value& start, const Game& before) : Game(start, &before) {}

Game::Game(const Value& start, const Game* before)
    : title(start["title"].text()), land(start["land"]), built(land, start["built"]), clock(start["clock"]) {
    if (before != nullptr) {
        land.version = before->land.version + 1;
        built.go_on_from(before->built);
    }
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

void gone_on(std::unique_ptr<Game>& game) {
    if (game->next) game = std::move(game->next);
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
    roll(clock.months_in(seconds));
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
        for (const auto& module : modules_) module->begins(turn);
        for (const auto& module : modules_) module->month(turn);
    }
}

// The questions about the land, what is built and the clock.
void Game::enter() {
    api.after = [this] { tell([](Module& module) { module.acted(); }); };
    api.question("game", [this](const Args&) -> Value {
        return Dict{{"title", title},
                    {"date", clock.date()},
                    {"day", clock.day()},
                    {"month", clock.month()},
                    {"year", clock.year()},
                    {"months", clock.months},
                    {"gone", clock.seconds / clock.seconds_per_month},
                    {"speed", clock.speed},
                    {"speeds", listed(speeds(), [](int one) { return one; })},
                    {"paused", clock.paused},
                    {"waiting", waiting()}};
    });
    api.question("versions", [this](const Args&) -> Value {
        Dict found{{"land", land.version},
                   {"built", built.version()},
                   {"railway", built.railway_version()},
                   {"months", clock.months - static_cast<int>(due_.size())}};
        if (built.apart()) found.set("rails", built.rails().version());
        return found;
    });
    api.question("land", [this](const Args&) { return drawn(land); });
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
        if (!land.grid().contains(cell)) return {};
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
    // The cells something was built or removed in since a version ("versions"), or something else than a building
    // alone, or null when that is too far back to know and everything has to be looked at again.
    api.question("built_since", [this](const Args& args) -> Value {
        const auto changes = built.changes_since(args.integer("version"));
        if (!changes) return {};
        std::set<Cell> found;
        for (const auto& [version, cell, building, many] : *changes)
            if (!building || !args.truth("but_buildings")) found.insert(cell);
        return listed(found, [](Cell cell) { return cell; });
    });
    // The same for what grows in the cells, as forests come and go: which kind of vegetation grows there now.
    api.question("land_since", [this](const Args& args) -> Value {
        const auto changed = land.planted_since(args.integer("version"));
        if (!changed) return {};
        return listed(*changed, [this](Cell cell) {
            return Dict{{"cell", cell}, {"vegetation", static_cast<int>(land.ground(cell).vegetation)}};
        });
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
