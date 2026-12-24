#include "regrid.hpp"

#include "game.hpp"

namespace rail {

namespace {

void move_cells(Value& saved, const Move& move) {
    if (saved.kind() == Value::Kind::CELL)
        saved = move.cell(saved.cell());
    else if (saved.kind() == Value::Kind::LIST)
        for (Value& one : saved.list()) move_cells(one, move);
    else if (saved.kind() == Value::Kind::DICT)
        saved.dict().each([&](Value& one) { move_cells(one, move); });
}

}  // namespace

void Move::flats(Value& saved) const {
    Ints found = saved.ints();
    for (int& one : found) one = flat(one);
    saved = std::move(found);
}

Dict regridded(const Game& game, const Land& land, int rows, int cols, const std::vector<Building>& more) {
    const Move move = {rows, cols, game.land.grid().cols(), land.grid().cols(), land.grid().row_step()};
    Value saved = game.save();
    move_cells(saved, move);
    Dict& start = saved.dict();
    start.set("land", land.start());
    for (Value& here : start["built"].dict()["cells"].list()) {
        List& cell = here.list();
        cell[0] = cell[0].integer() + rows;
        cell[1] = cell[1].integer() + cols;
    }
    Constructions built(land, start.at("built"));
    for (const Building& one : more)
        if (!built.why_not(one)) built.build(one);
    start.set("built", built.start());
    game.tell([&](const Module& part) { part.moved(start, move); });
    return std::move(start);
}

}  // namespace rail
