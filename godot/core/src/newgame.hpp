// A new game (railroads.newgame): the land of the place it is played on, grown from the start of history to the year
// play begins. It is made a step at a time, so that whoever waits for it sees how far it has got.
#pragma once

#include <cstdint>
#include <memory>
#include <optional>
#include <string>

#include "growth/before_play.hpp"
#include "places/lot_plan.hpp"
#include "places/place_map.hpp"

namespace rail {

// What a game is set up with: a start map by its key or places::ANYWHERE, the seed everything in it is drawn from, the
// year play begins in, the difficulty and the cash, that of the difficulty when not said.
struct NewGameSettings {
    std::string map;
    std::int64_t seed = 0;
    int start_year = 0;
    std::string difficulty;
    std::optional<double> cash;
    std::string grid;  // "hex" or "square"

    static NewGameSettings from(const Value& read);
};

class NewGame {
public:
    explicit NewGame(NewGameSettings settings);

    void step();
    bool over() const { return game_ != nullptr; }
    double share() const;  // of all there is to do
    // What is being done, in the words of the waiting screen, and the year the map has come to.
    const std::string& says() const { return says_; }
    int year() const { return history_ ? history_->year() : 0; }
    // The map as it grows, once it does; and the game, once it is over.
    Game* growing() { return history_ ? &history_->game() : nullptr; }
    std::unique_ptr<Game> take() { return std::move(game_); }

private:
    void find_place();
    void begin();

    NewGameSettings settings_;
    std::string says_;
    std::shared_ptr<const places::PlaceMap> place_;
    std::optional<places::LotPlan> plan_;
    std::unique_ptr<BeforePlay> history_;
    std::unique_ptr<Game> game_;
};

}  // namespace rail
