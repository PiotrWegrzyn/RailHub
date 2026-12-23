// The player's trains: their schedules, their way over the track, and what they load.
#pragma once

#include "../game.hpp"

namespace rail {

class Trains final : public Module {
public:
    explicit Trains(Game& game) : game_(game) {}

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void roll(double months) override;
    void month(const Turn& turn) override;

private:
    [[maybe_unused]] Game& game_;
};

}  // namespace rail
