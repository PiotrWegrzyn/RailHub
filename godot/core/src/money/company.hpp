// What the player's company is worth, the target set for 1 January of END_YEAR, going bankrupt
// (railroads.sim.company), what happened each year (railroads.sim.stats) and the news of history
// (railroads.sim.happenings). What history puts up and pulls down on the map is not here.
#pragma once

#include <map>
#include <optional>
#include <string>
#include <vector>

#include "../game.hpp"
#include "by.hpp"

namespace rail {

struct CompanyValue {
    double cash = 0.0, shares = 0.0;
    double stations = 0.0, track = 0.0, trains = 0.0;  // the share of their price today that counts
    double total() const { return cash + shares + stations + track + trains; }
};

// What the player has to be told before time goes on.
struct News {
    std::string title, text;
    bool bad = false;
    bool ends_game = false;
};

// News of history, with what it changes in the game a line each.
struct Headline {
    std::string date, title, story;
    std::vector<std::string> changes;
    bool big = false;  // the player has to read it before time goes on
};

class Company final : public Module {
public:
    explicit Company(Game& game) : game_(game) {}

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void roll(double months) override;
    bool holds() const override { return !news_.empty() || !bankrupt_.empty(); }
    void month(const Turn& turn) override;

    CompanyValue value() const;
    double station_cost(Cell station) const;  // as it stands, today
    double target() const;
    Difficulty difficulty() const { return difficulty_; }

    // Has the player told something; what comes up as a month begins waits for the company's own news.
    void tell(News news);
    // Counts a car that left cargo at a station other than the one it was loaded at.
    void deliver(Good good, int cars = 1);

private:
    struct Worth {
        int year, month;
        double worth;
    };
    struct Year {
        int stations = 0, population = 0;
    };

    void close_year(int year);
    void begin(const Turn& turn);
    void happen(const Turn& turn);
    Value bar() const;

    Game& game_;
    Difficulty difficulty_ = Difficulty::NORMAL;
    std::vector<Worth> values_;  // at the start of each month
    int months_in_red_ = 0;
    std::string reached_, bankrupt_;  // the dates, empty before
    std::optional<bool> met_;
    bool warned_ = false;
    std::vector<News> news_;
    bool turning_ = false;
    std::vector<News> told_;  // as a month began
    std::vector<Headline> headlines_;  // of the month begun last
    std::map<int, By<Good, int>> delivered_;
    std::map<int, Year> years_;
    mutable int track_at_ = -1;  // the railway version the track's cost was added up for
    mutable double track_cost_ = 0.0;
};

}  // namespace rail
