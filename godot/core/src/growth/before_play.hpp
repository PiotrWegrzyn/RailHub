// The years before play (railroads.mapgen.seeding): a land nobody lives on yet, grown from the start of history to the
// year play begins, or to the one it is bought in, several years at a step by the same rules as in play.
#pragma once

#include <memory>
#include <utility>
#include <vector>

#include "../game.hpp"
#include "growth.hpp"

namespace rail {

class BeforePlay {
public:
    // `land` as a start has it, and the boards of a game in play, or none for the world growing by itself.
    BeforePlay(const Value& land, const Value& boards, Luck luck, int until, GrowthRule rule = {});

    void step();
    bool over() const { return left_ == 0; }
    double share() const;  // of its years
    int year() const { return game_->clock.year(); }

    // The map as it stands, and the luck it goes on with.
    Game& game() { return *game_; }
    Growth& growth() { return game_->module<Growth>(); }
    // The people there were at the end of each year.
    const std::vector<std::pair<int, int>>& people() const { return people_; }

private:
    std::unique_ptr<Game> game_;
    int months_ = 0, left_ = 0;
    std::vector<std::pair<int, int>> people_;
};

// Land just bought (railroads.land), grown on its own to the year of the game it joins, by the game's boards and with
// its luck. It keeps only some of the buildings every map is sure to have, and each one-off building of the game's not
// built yet may have come up there.
struct NewLand {
    std::unique_ptr<BeforePlay> history;
    Novelties novelties;
};
NewLand grow_new_land(Game& game, const Land& bare);

}  // namespace rail
