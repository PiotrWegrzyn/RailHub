// What the player lays, builds, moves and clears: track, stations, facilities, land.
#pragma once

#include <memory>

#include "../game.hpp"
#include "clearing.hpp"
#include "lots.hpp"
#include "room.hpp"
#include "routes.hpp"
#include "shares.hpp"
#include "stations.hpp"

namespace rail {

class Boards;

// What building or clearing something costs, all told, or why it can't be done.
struct Quote {
    std::optional<double> price;
    double site = 0.0;  // how much of it is clearing the cell
    std::string problem;
    int moved = 0;     // buildings it moves aside or takes down
    int angering = 0;  // how many of them are not the player's own, which angers people
    int cells = 0;     // that track is laid in
    Buildings leaving;  // those it moves
};

// What a call of a question or an action says of the track or the stop it wants.
std::optional<Ends> ends_of(const Args& args);
TrackWish wish_of(const Args& args);

// What opens a kind of bridge, in a few words: nothing for one always open.
std::string bridge_opened_from(Bridge bridge);

class Works final : public Module {
public:
    explicit Works(Game& game);

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void month(const Turn& turn) override;
    void station_moved(Cell from, Cell to) override { stations_.moved(from, to); }
    void station_gone(Cell station) override { stations_.gone(station); }

    Stations& stations() { return stations_; }
    const Stations& stations() const { return stations_; }
    Shares& shares() { return shares_; }
    const Shares& shares() const { return shares_; }
    const Lots& lots() const { return lots_; }
    // How angry people are with the company for moving their buildings.
    int anger() const { return anger_; }

    // What the window of a station shows of the station itself: its name, level, reach, storage,
    // facilities and shed, with what more of each costs.
    Dict about(Cell station);
    double upkeep() const;  // of every station, a month

    // On squares the railway lies on small squares of its own: there the cells track runs between and the cell of a
    // station to build or to move one to are small squares, and `small` is the one the bulldozer points at in its cell.
    // `moving` is the station that would move there.
    Quote station_quote(Cell cell, std::optional<Ends> ends = std::nullopt, std::optional<Cell> moving = std::nullopt) const;
    Quote platform_quote(Cell cell) const;
    Quote facility_quote(Cell station, Facility facility, Cell cell) const;
    Quote track_quote(const Route& route) const;
    Quote clearing_quote(Cell cell, BulldozeFilter only, std::optional<Cell> small = std::nullopt) const;
    // The way a station put there lies unless the player turns it.
    Ends station_lies(Cell cell) const;
    // Everything as it would stand once laid or built, for showing it before the player clicks, and the
    // cells that would change. No building goes up again elsewhere there: where it would is left to chance.
    struct Planned {
        Constructions built;
        std::set<Cell> cells;
        // Where the railway lies on small squares of its own, `cells` are those and these the cells of the stations
        // that would change.
        std::set<Cell> stood;
    };
    std::optional<Planned> planned(const Args& args);
    // With every kind of bridge open now.
    std::optional<Route> plan(Cell start, Cell end, TrackWish wish);
    // Goes on looking for it for so many milliseconds; whether that is over.
    bool plan_on(Cell start, Cell end, TrackWish wish, double ms);

    // Each says how it went, as an action does.
    Dict build_station(Cell cell, std::optional<Ends> ends);
    Dict move_station(Cell from, Cell to, std::optional<Ends> ends);
    Dict add_platform(Cell station, Cell cell, std::optional<Ends> ends);
    Dict add_facility(Cell station, Facility facility, Cell cell, std::optional<Ends> ends);
    Dict lay_track(Cell start, Cell end, const TrackWish& wish);
    Dict bulldoze(Cell cell, BulldozeFilter only, std::optional<Cell> small = std::nullopt);
    Dict buy_land(Lot lot);

    // What people had to say as the month began, a title and its story.
    const std::vector<std::pair<std::string, std::string>>& news() const { return news_; }

private:
    void enter_stations(Api& api);
    void enter_building(Api& api);
    void enter_drawn(Api& api);
    void enter_planned(Api& api);
    void enter_takers(Api& api);
    void enter_land(Api& api);
    void replace(const Annex& shed);
    bool apart() const { return game_.built.apart(); }
    // What the bulldozer takes of a railway on small squares: the track of the small square it points at, and the
    // station whose platform that is part of unless it takes track alone.
    std::vector<Track> track_cleared(std::optional<Cell> small) const;
    std::optional<Cell> station_cleared(Cell cell, BulldozeFilter only, std::optional<Cell> small) const;
    // Pays for something at a station, or says why it can't be had.
    std::optional<Dict> unpaid(std::optional<double> price, std::string_view line);
    double facility_costs(Facility facility) const;
    Quote leaving(double price, double site, const Buildings& buildings) const;
    // Raises people's anger by the buildings a quote moved; what to tell the player of it.
    std::string angered(const Quote& quote, std::string_view done = "moved aside");
    void pay_for_station(double site);
    int era() const;

    Game& game_;
    Stations stations_;
    Shares shares_;
    Lots lots_;
    Room room_;
    std::unique_ptr<Planner> planner_;
    const Grid* planner_grid_ = nullptr;  // the grid it was made for
    // The way looked for or found last, as what it costs, how it would look and laying it are asked for one
    // after another.
    struct Found {
        Cell start, end;
        TrackWish wish;
        int built = 0, land = 0;
        bool operator==(const Found&) const = default;
    };
    std::optional<Found> looked_for_;
    std::optional<Steps<std::optional<Route>>> looking_;
    std::optional<Route> found_;
    int anger_ = 0;
    std::vector<std::pair<std::string, std::string>> news_;
};

}  // namespace rail
