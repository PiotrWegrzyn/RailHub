// What the player lays, builds, moves and clears: track, stations, facilities, land.
#pragma once

#include "../game.hpp"

namespace rail {

class Works final : public Module {
public:
    explicit Works(Game& game) : game_(game) {}

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void month(const Turn& turn) override;

private:
    [[maybe_unused]] Game& game_;
};

}  // namespace rail
