// What the player lays, builds, moves and clears: track, stations, facilities, land.
#pragma once

#include "../game.hpp"
#include "opened.hpp"
#include "stations.hpp"

namespace rail {

class Works final : public Module {
public:
    explicit Works(Game& game) : game_(game), stations_(game.land, game.built) {}

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void month(const Turn& turn) override;

    Stations& stations() { return stations_; }
    const Stations& stations() const { return stations_; }
    int anger() const { return anger_; }
    int era() const { return opened_.era; }

    // What the window of a station shows of the station itself: its name, level, reach, storage,
    // facilities and shed, with what more of each costs.
    Dict about(Cell station);
    double upkeep() const;  // of every station, a month

private:
    void enter_stations(Api& api);
    void replace(const Annex& shed);
    // Pays for something at a station, or says why it can't be had.
    std::optional<Dict> unpaid(std::optional<double> price, std::string_view line);

    Game& game_;
    Stations stations_;
    Opened opened_;
    int anger_ = 0;
};

}  // namespace rail
