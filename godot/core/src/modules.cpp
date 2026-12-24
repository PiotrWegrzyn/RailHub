// The parts of the rules, in the order their months are played. Each folder makes its own.
#include "building/building.hpp"
#include "game.hpp"
#include "growth/growth.hpp"
#include "money/boards.hpp"
#include "money/company.hpp"
#include "money/money.hpp"
#include "streets/streets.hpp"
#include "trade/trade.hpp"
#include "trains/trains.hpp"

namespace rail {

void add_modules(Game& game) {
    game.add(std::make_unique<Boards>(game));
    game.add(std::make_unique<Money>(game));
    game.add(std::make_unique<Trade>(game));
    game.add(std::make_unique<Works>(game));
    game.add(std::make_unique<Growth>(game));
    game.add(std::make_unique<Trains>(game));
    game.add(std::make_unique<Streets>(game));
    game.add(std::make_unique<Company>(game));
}

}  // namespace rail
