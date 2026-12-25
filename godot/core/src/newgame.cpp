#include "newgame.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>

#include "money/boards.hpp"
#include "tables.hpp"

namespace rail {

namespace {

int whole(const Value& value) { return static_cast<int>(value.integer()); }

const std::string& normal() {
    static const std::string NAME = table("company", "Difficulty")[1][1].text();
    return NAME;
}

std::string lying_at(const places::Bounds& bounds) {
    const double lon = (bounds.west + bounds.east) / 2, lat = (bounds.south + bounds.north) / 2;
    char words[64];
    std::snprintf(words, sizeof words, "%.2f°%s %.2f°%s", std::abs(lat), lat >= 0 ? "N" : "S", std::abs(lon), lon >= 0 ? "E" : "W");
    return words;
}

// The middle of a day in January.
double seconds_to(int day) {
    static constexpr int JANUARY = 31;
    return table("clock", "SECONDS_PER_MONTH").real() * (day - 0.5) / JANUARY;
}

Luck luck_of(std::int64_t seed) { return Luck(static_cast<std::uint32_t>(seed)); }

}  // namespace

NewGameSettings NewGameSettings::from(const Value& read) {
    const auto text = [&](const char* key, std::string otherwise) {
        const Value* held = read.find(key);
        return held == nullptr ? std::move(otherwise) : held->text();
    };
    NewGameSettings found;
    found.map = text("map", table("maps", "START_MAPS")[0]["key"].text());
    found.seed = read["seed"].integer();
    // Play begins from the year the first railway could be laid to the year before the last.
    found.start_year = std::clamp(whole(read["start_year"]), whole(table("newgame", "EARLIEST_START_YEAR")), whole(table("clock", "END_YEAR")) - 1);
    found.difficulty = text("difficulty", normal());
    if (const Value* cash = read.find("cash")) found.cash = cash->real();
    found.grid = text("grid", places::HEXAGONS);
    return found;
}

NewGame::NewGame(NewGameSettings settings) : settings_(std::move(settings)) {
    says_ = settings_.map == places::ANYWHERE ? "Starting at " + lying_at(places::random_place(settings_.seed)) : "Loading the land there";
}

double NewGame::share() const { return over() ? 1.0 : history_ ? history_->share() : 0.0; }

void NewGame::step() {
    if (over()) return;
    if (!place_) return find_place();
    if (!history_->over()) history_->step();
    else begin();
}

void NewGame::find_place() {
    place_ = places::place_map(settings_.map, settings_.seed, settings_.grid);
    plan_ = places::LotPlan::of_new_game(settings_.map, *place_);
    const Land land = plan_->land_of(places::start_lots(place_->middle().grid()), *place_);
    history_ = std::make_unique<BeforePlay>(land.start(), Value(), luck_of(settings_.seed), settings_.start_year);
    says_ = "Generating map from year " + std::to_string(history_->year()) + " to " + std::to_string(settings_.start_year);
}

// What grew before play stands on the map as play begins, but what the buildings held and how they fared is forgotten:
// a month of trade says that anew.
void NewGame::begin() {
    Game& grown = history_->game();
    Dict boards;
    grown.module<Boards>().mark_up(table("company", "PRICE_FACTORS")[settings_.difficulty].real());
    grown.module<Boards>().save(boards);
    int land_cells = 0;
    for (const std::uint8_t terrain : place_->middle().terrain) land_cells += terrain == static_cast<int>(Terrain::LAND);
    Luck picking = luck_of(settings_.seed + 3);
    const Value start = Dict{
        {"title", settings_.map == places::ANYWHERE
                      ? "Seed " + std::to_string(settings_.seed) + ", " + lying_at(places::random_place(settings_.seed))
                      : places::start_map(settings_.map)["title"].text() + ", seed " + std::to_string(settings_.seed)},
        {"land", grown.land.start()},
        {"built", grown.built.start()},
        {"clock", Dict{{"first_year", settings_.start_year},
                       {"months", 0},
                       {"seconds", seconds_to(whole(table("newgame", "START_DAY")))},
                       {"seconds_per_month", table("clock", "SECONDS_PER_MONTH")},
                       {"speed", 1},
                       {"paused", true}}},
        {"tiles", boards.at("tiles")},
        {"money", Dict{{"cash", settings_.cash.value_or(table("company", "START_CASHES")[settings_.difficulty].real())},
                       {"month", Dict()},
                       {"last_month", Dict()},
                       {"years", Dict()},
                       {"months", List()}}},
        {"company", Dict{{"goal", Dict{{"difficulty", settings_.difficulty},
                                       {"values", List()},
                                       {"months_in_red", 0},
                                       {"reached", Value()},
                                       {"met", Value()},
                                       {"bankrupt", Value()},
                                       {"warned", false},
                                       {"news", List()}}},
                         {"years", listed(history_->people(), [](const auto& one) { return List{one.first, 0, one.second}; })},
                         {"delivered", List()}}},
        {"building", Dict{{"stations", List()},
                          {"names", List()},
                          {"numbered", 0},
                          {"places", places::names_near(grown.land)},
                          {"anger", 0},
                          {"shares", List()}}},
        {"lots", Dict{{"radius", plan_->radius()},
                      {"middle", List{plan_->middle().row, plan_->middle().col}},
                      {"owned", listed(places::start_lots(place_->middle().grid()), [](Lot lot) { return as_value(lot); })},
                      {"bought", 0},
                      {"map", settings_.map},
                      {"seed", settings_.seed}}},
        {"growth", Growth::begun(luck_of(settings_.seed + 1), Novelties::pick(land_cells, picking).value(), history_->growth().garrisons())}};
    history_.reset();
    game_ = std::make_unique<Game>(start);
    game_->module<Growth>().trade_first();
}

}  // namespace rail
