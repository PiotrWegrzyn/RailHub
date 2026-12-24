// The rules without Godot: opens a start and does what the command line says, in order.
//
//   bin/railcore data/starts/poland-1868.json --months 12 --ask game --ask built '{"cell":[55,53]}'

#include <chrono>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <sstream>

#include "game.hpp"
#include "newgame.hpp"
#include "places/place_map.hpp"
#include "tables.hpp"

namespace {

const char* const HELP = R"(railcore START.json [what to do, in this order]
  --months N          plays N months, the trains moving in --frames N equal steps in each
  --rolls N           moves the trains on by N of those steps, without turning a month
  --seconds S         lets S seconds of play pass, in one frame
  --paused S          the same while the game is paused
  --ask NAME [ARGS]   prints the answer to a question; ARGS is JSON, a cell in it [row, col],
                      or @FILE holding it
  --act NAME [ARGS]   does something and prints how it went
  --each FILE         asks and does what each line of it says, as ["ask" or "act", NAME, {ARGS}]
                       or ["roll", N]
  --names             lists every question and action
  --save FILE         writes the game as a start
  --time              says how long each of the rest took
  --tables DIR        where the tables are, before START.json (data/tables beside bin/)
railcore --new '{"map":"poland","seed":7,"start_year":1850}' [the same]
                      begins a new game instead, with "difficulty" and "cash" if they are given
railcore --place MAP  prints the land a new game on a start map has, poland, or on the random place of
                      a seed, 1234, and that of four rings of lots round it
)";

std::string read_file(const std::filesystem::path& path) {
    std::ifstream file(path, std::ios::binary);
    if (!file) throw rail::Wrong("Can't read " + path.string());
    std::ostringstream all;
    all << file.rdbuf();
    return all.str();
}

rail::Dict read_args(int argc, char** argv, int& at) {
    if (at + 1 >= argc || (argv[at + 1][0] != '{' && argv[at + 1][0] != '@')) return {};
    const std::string given = argv[++at];
    return rail::read_json(given[0] == '@' ? read_file(given.substr(1)) : given).dict();
}

}  // namespace

int main(int argc, char** argv) try {
    std::filesystem::path tables = std::filesystem::canonical(argv[0]).parent_path() / "../data/tables";
    int at = 1;
    if (at + 1 < argc && std::strcmp(argv[at], "--tables") == 0) {
        tables = argv[at + 1];
        at += 2;
    }
    const bool place_asked = at + 1 < argc && std::strcmp(argv[at], "--place") == 0;
    const bool new_asked = at + 1 < argc && std::strcmp(argv[at], "--new") == 0;
    if (at >= argc || (argv[at][0] == '-' && !place_asked && !new_asked)) {
        std::fputs(HELP, stderr);
        return 2;
    }
    for (const auto& one : std::filesystem::directory_iterator(tables))
        if (one.path().extension() == ".json") rail::add_table(one.path().stem().string(), read_file(one.path()));
    const std::filesystem::path repository = tables / "../../..";
    rail::places::find_places_in(repository / "world", repository / "src/railroads/maps");
    if (place_asked) {
        const std::string map = argv[at + 1];
        const bool is_seed = map.find_first_not_of("0123456789") == std::string::npos;
        std::cout << rail::places::place_told(is_seed ? rail::places::ANYWHERE : map, is_seed ? std::stoi(map) : 0, 4).json() << '\n';
        return 0;
    }
    std::unique_ptr<rail::Game> game;
    if (new_asked) {
        rail::NewGame made(rail::NewGameSettings::from(rail::read_json(argv[++at])));
        while (!made.over()) made.step();
        game = made.take();
    } else {
        game = std::make_unique<rail::Game>(rail::read_json(read_file(argv[at])));
    }
    bool timed = false;
    int frames = 300;
    int problems = 0;
    for (++at; at < argc; ++at) {
        const std::string what = argv[at];
        const auto next = [&]() -> std::string {
            if (at + 1 >= argc) throw rail::Wrong(what + " needs something after it");
            return argv[++at];
        };
        const auto began = std::chrono::steady_clock::now();
        std::string trouble;
        if (what == "--months") {
            game->play_months(std::stoi(next()), frames);
        } else if (what == "--frames") {
            frames = std::stoi(next());
            continue;
        } else if (what == "--rolls") {
            for (int count = std::stoi(next()); count > 0; --count) game->roll(1.0 / frames);
        } else if (what == "--seconds" || what == "--paused") {
            game->clock.paused = what == "--paused";
            game->advance(std::stod(next()));
        } else if (what == "--ask" || what == "--act") {
            const std::string name = next();
            const rail::Dict args = read_args(argc, argv, at);
            const rail::Value answer =
                what == "--ask" ? game->api.ask(name, args, trouble) : game->api.act(name, args, trouble);
            rail::gone_on(game);
            std::cout << answer.json() << '\n';
        } else if (what == "--each") {
            std::istringstream lines(read_file(next()));
            for (std::string line; std::getline(lines, line);) {
                const rail::Value call = rail::read_json(line);
                if (call[0].text() == "roll") {
                    for (auto count = call[1].integer(); count > 0; --count) game->roll(1.0 / frames);
                    continue;
                }
                const std::string& name = call[1].text();
                const rail::Dict& args = call[2].dict();
                std::string wrong;
                const rail::Value answer = call[0].text() == "ask" ? game->api.ask(name, args, wrong)
                                                                   : game->api.act(name, args, wrong);
                rail::gone_on(game);
                std::cout << answer.json() << '\n';
                if (!wrong.empty()) trouble += name + ": " + wrong + "\n";
            }
        } else if (what == "--names") {
            for (const rail::Value& one : game->api.names())
                std::cout << one["kind"].text() << ' ' << one["name"].text() << '\n';
        } else if (what == "--save") {
            std::ofstream(next(), std::ios::binary) << game->save().json();
        } else if (what == "--time") {
            timed = true;
            continue;
        } else {
            throw rail::Wrong("Unknown: " + what);
        }
        if (!trouble.empty()) {
            std::cerr << trouble << '\n';
            ++problems;
        }
        if (timed) {
            const std::chrono::duration<double, std::milli> took = std::chrono::steady_clock::now() - began;
            std::cerr << what << ": " << took.count() << " ms\n";
        }
    }
    return problems == 0 ? 0 : 1;
} catch (const std::exception& wrong) {
    std::cerr << wrong.what() << '\n';
    return 1;
}
