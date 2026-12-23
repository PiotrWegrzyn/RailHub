// The company's money: what it has, earns and pays, its debt and its shares.
#pragma once

#include "../game.hpp"

namespace rail {

class Money final : public Module {
public:
    explicit Money(Game& game) : game_(game) {}

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void month(const Turn& turn) override;

private:
    [[maybe_unused]] Game& game_;
};

}  // namespace rail
