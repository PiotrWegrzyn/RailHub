#include "company.hpp"

#include <algorithm>
#include <utility>

#include "../building/building.hpp"
#include "../growth/growth.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "../trade/events.hpp"
#include "../trade/points.hpp"
#include "../trade/trade.hpp"
#include "../trains/trains.hpp"
#include "../words.hpp"
#include "boards.hpp"
#include "money.hpp"
#include "prices.hpp"

namespace rail {

namespace {

int whole(const char* file, const char* constant) { return static_cast<int>(table(file, constant).integer()); }

int bankrupt_months() {
    static const int MONTHS = whole("company", "BANKRUPT_MONTHS");
    return MONTHS;
}

int end_year() {
    static const int YEAR = whole("clock", "END_YEAR");
    return YEAR;
}

Value value_of(const News& news) {
    return Dict{{"title", news.title}, {"text", news.text}, {"bad", news.bad}, {"ends_game", news.ends_game}};
}

Value value_of(const Headline& one) {
    return Dict{{"date", one.date},
                {"title", one.title},
                {"story", one.story},
                {"changes", listed(one.changes, [](const std::string& line) { return line; })},
                {"big", one.big}};
}

Value or_nothing(const std::string& text) { return text.empty() ? Value() : Value(text); }

}  // namespace

void Company::load(const Dict& start) {
    const Value* read = start.find("company");
    if (read == nullptr) return;
    const Value& goal = (*read)["goal"];
    const auto text = [&](const char* key) { return goal[key] ? goal[key].text() : std::string(); };
    difficulty_ = named<Difficulty>(goal["difficulty"].text());
    for (const Value& one : goal["values"].list())
        values_.push_back({static_cast<int>(one[0].integer()), static_cast<int>(one[1].integer()), one[2].real()});
    months_in_red_ = static_cast<int>(goal["months_in_red"].integer());
    reached_ = text("reached");
    bankrupt_ = text("bankrupt");
    if (goal["met"]) met_ = goal["met"].truth();
    warned_ = goal["warned"].truth();
    below_nothing_ = game_.module<Money>().cash < 0;
    for (const Value& one : goal["news"].list())
        news_.push_back({one["title"].text(), one["text"].text(), one["bad"].truth(), one["ends_game"].truth()});
    for (const Value& one : (*read)["years"].list())
        years_[static_cast<int>(one[0].integer())] = {static_cast<int>(one[1].integer()), static_cast<int>(one[2].integer())};
    for (const Value& one : (*read)["delivered"].list())
        delivered_[static_cast<int>(one[0].integer())] =
            By<Good, int>(one[1], 0, [](const Value& cars) { return static_cast<int>(cars.integer()); });
}

void Company::save(Dict& start) const {
    const auto counted = [](const By<Good, int>& cars) {
        Dict found;
        for (const Good good : all_of<Good>())
            if (cars[good] != 0) found.set(name_of(good), cars[good]);
        return found;
    };
    Dict goal = {{"difficulty", name_of(difficulty_)},
                 {"values", listed(values_, [](const Worth& one) { return List{one.year, one.month, one.worth}; })},
                 {"months_in_red", months_in_red_},
                 {"reached", or_nothing(reached_)},
                 {"met", met_ ? Value(*met_) : Value()},
                 {"bankrupt", or_nothing(bankrupt_)},
                 {"warned", warned_},
                 {"news", listed(news_, [](const News& one) { return value_of(one); })}};
    start.set("company",
              Dict{{"goal", std::move(goal)},
                   {"years", listed(years_,
                                    [](const auto& one) {
                                        return List{one.first, one.second.stations, one.second.population};
                                    })},
                   {"delivered", listed(delivered_, [&](const auto& one) { return List{one.first, counted(one.second)}; })}});
}

void Company::enter(Api& api) {
    api.question("bar", [this](const Args&) { return bar(); });
    api.question("headlines", [this](const Args&) -> Value {
        return listed(headlines_, [](const Headline& one) { return value_of(one); });
    });
    api.question("worth_history", [this](const Args&) -> Value {
        return listed(values_, [](const Worth& one) {
            return Dict{{"year", one.year}, {"month", one.month}, {"worth", one.worth}};
        });
    });
    api.question("years", [this](const Args&) -> Value {
        std::map<int, Year> years = years_;
        years[game_.clock.year_of(game_.months())] = standing();
        List found;
        for (const auto& [year, one] : years) {
            Dict cars;
            if (const auto delivered = delivered_.find(year); delivered != delivered_.end())
                for (const Good good : all_of<Good>())
                    if (delivered->second[good] != 0) cars.set(name_of(good), delivered->second[good]);
            found.push_back(Dict{{"year", year},
                                 {"playing", year >= game_.clock.first_year},
                                 {"stations", one.stations},
                                 {"population", one.population},
                                 {"delivered", std::move(cars)}});
        }
        return found;
    });
    api.action("read_news", [this](const Args&) -> Value {
        if (news_.empty()) return refused("There is no news to read");
        news_.erase(news_.begin());
        return done();
    });
    api.question("note_company", [this](const Args&) -> Value {
        const CompanyValue now = value();
        Dict start;
        save(start);
        Dict found = start.at("company").dict();
        found.set("worth", List{now.cash, now.shares, now.stations, now.track, now.trains});
        found.set("headlines", listed(headlines_, [](const Headline& one) { return value_of(one); }));
        return found;
    });
}

Value Company::bar() const {
    const Clock& clock = game_.clock;
    const Boards& boards = game_.module<Boards>();
    const Money& money = game_.module<Money>();
    const CompanyValue now = value();
    const std::string date = clock.date();
    int lowest = 0;
    for (const GoodsTile tile : all_of<GoodsTile>())
        if (const int level = boards.now().supply[tile]; level > 0 && (lowest == 0 || level < lowest)) lowest = level;
    return Dict{{"date", std::to_string(clock.day()) + " " + date},
                {"day", clock.day()},
                {"month_name", date.substr(0, date.find(' '))},
                {"year", clock.year()},
                {"era", boards.era()},
                {"era_since", boards.era_year(boards.era())},
                {"lowest_supply", lowest},
                {"paused", clock.paused},
                {"speed", clock.speed},
                {"speeds", listed(speeds(), [](int one) { return one; })},
                {"cash", money.cash},
                {"month", money.this_month().dict()},
                {"last_month", money.last_month().dict()},
                {"worth", Dict{{"cash", now.cash},
                               {"shares", now.shares},
                               {"stations", now.stations},
                               {"track", now.track},
                               {"trains", now.trains}}},
                {"goal", Dict{{"difficulty", name_of(difficulty_)},
                              {"target", target()},
                              {"met", met_ ? Value(*met_) : Value()},
                              {"reached", or_nothing(reached_)},
                              {"bankrupt", or_nothing(bankrupt_)},
                              {"months_left", bankrupt_months() - months_in_red_},
                              {"news", listed(news_, [](const News& one) { return value_of(one); })}}},
                {"title", game_.title}};
}

double Company::target() const {
    static const By<Difficulty, double> TARGETS(table("company", "TARGETS"), 0.0, [](const Value& v) { return v.real(); });
    return TARGETS[difficulty_];
}

double Company::station_cost(Cell station) const {
    const Boards& boards = game_.module<Boards>();
    const Stations& stations = game_.module<Works>().stations();
    double levels = 0.0, storage = 0.0;
    Sum facilities;
    for (int level = 1; level <= stations.level(station); ++level) levels += level_price(level, boards.wagons());
    for (int upgrade = 0; upgrade < stations.storage(station); ++upgrade) storage += storage_price(upgrade, boards.wagons());
    for (const Facility facility : stations.facilities(station))
        facilities += facility_price(facility, boards.market_price(rules_of(facility).good));
    return levels + storage + facilities;
}

CompanyValue Company::value() const {
    static const double SHARE = table("company", "BOOK_SHARE").real();
    const Constructions& built = game_.built;
    if (track_at_ != built.railway_version()) {
        track_cost_ = sum_of(built.track(), [&](const Track& one) { return track_price(one, game_.land.ground(one.cell)); });
        track_at_ = built.railway_version();
    }
    CompanyValue found;
    found.cash = game_.module<Money>().cash;
    found.shares = game_.module<Trade>().owners().worth();
    found.stations = sum_of(built.stations(), [&](Cell one) { return station_cost(one); }) * SHARE;
    found.track = track_cost_ * SHARE;
    found.trains = game_.module<Trains>().prices() * SHARE;
    return found;
}

void Company::deliver(Good good, int cars) { delivered_[game_.module<Boards>().year()][good] += cars; }

// A debt is told of in the frame after it was made, once the month that may have turned with it is counted.
void Company::roll(double) {
    const double cash = game_.module<Money>().cash;
    if (!std::exchange(below_nothing_, cash < 0) || cash >= 0 || warned_ || !bankrupt_.empty()) return;
    warned_ = true;
    news_.push_back({"Cash below nothing",
                     "If " + std::to_string(bankrupt_months() - months_in_red_) +
                         " more months begin with your cash below nothing, the company goes bankrupt and the game ends.",
                     true});
}

void Company::begins(const Turn& turn) {
    if (turn.new_year()) years_[turn.year - 1] = standing();
}

void Company::month(const Turn& turn) {
    headlines_.clear();
    begin(turn);
    happen(turn);
    for (const auto& [title, text] : game_.module<Works>().news()) news_.push_back({title, text});
    below_nothing_ = game_.module<Money>().cash < 0;
    for (const Headline& one : headlines_) {
        if (!one.big) continue;
        std::string text = one.story + "\n";
        for (const std::string& line : one.changes) text += "\n" + line;
        news_.push_back({one.title, text, true});
    }
    if (turn.new_year())
        for (const std::string& news : game_.module<Boards>().news()) news_.push_back({"A new era", news});
}

Company::Year Company::standing() const {
    Year found = {static_cast<int>(game_.built.stations().size()), 0};
    for (const Cell cell : game_.built.cells())
        for (const Construction& one : game_.built.at(cell))
            if (const auto* building = std::get_if<Building>(&one)) found.population += people_in(building->kind);
    return found;
}

void Company::begin(const Turn& turn) {
    if (!bankrupt_.empty()) return;
    const std::string date = game_.clock.date_of(turn.months);
    const std::string end = "1 January " + std::to_string(end_year());
    const CompanyValue now = value();
    const double worth = now.total();
    values_.push_back({turn.year, turn.month, worth});
    if (worth >= target() && reached_.empty()) {
        reached_ = date;
        news_.push_back({"Target reached", "Your company is worth " + dollars(worth) + ", past the " + dollars(target()) +
                                               " set for " + end + ". Keep it there until then."});
    }
    if (turn.year >= end_year() && !met_) {
        met_ = worth >= target();
        news_.push_back({std::string("Target ") + (*met_ ? "met" : "missed"),
                         "On " + end + " your company is worth " + dollars(worth) + "; the target was " +
                             dollars(target()) + ". You can play on.",
                         !*met_});
    }
    months_in_red_ = now.cash < 0 ? months_in_red_ + 1 : 0;
    if (now.cash >= 0) warned_ = false;
    if (months_in_red_ < bankrupt_months()) return;
    bankrupt_ = date;
    news_.push_back({"Bankrupt",
                     "Your cash stayed below nothing for " + std::to_string(bankrupt_months()) +
                         " months in a row. The company is wound up in " + date + ".",
                     true, true});
}

void Company::happen(const Turn& turn) {
    const Growth& growth = game_.module<Growth>();
    if (!growth.has_history()) return;
    const std::string date = game_.clock.date_of(turn.months);
    const bool east = in_eastern_bloc(game_.land.bounds);
    for (const Event& event : events())
        if (turn.new_year() && event.war && event.year + event.years == turn.year)
            headlines_.push_back({date, "Peace", event.title + " is over, and the soldiers go home.",
                                  {std::to_string(growth.disbanded()) + " military buildings pulled down"}, false});
    for (const Event& event : events())
        if (event.year == turn.year && event.month == turn.month && (east || !event.east_only))
            headlines_.push_back({date, event.title, event.story, event.changes(), event.big});
}

}  // namespace rail
