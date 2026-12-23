// What buildings make and take, and how goods pass between them and the stations.
#pragma once

#include "../game.hpp"

namespace rail {

class Trade final : public Module {
public:
    explicit Trade(Game& game) : game_(game) {}

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void month(const Turn& turn) override;

private:
    [[maybe_unused]] Game& game_;
};

}  // namespace rail
