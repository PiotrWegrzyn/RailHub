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
    // A railway kept apart lies on small squares, so many to a cell's side, which move so many times as far; so does
    // the small square a station's trains stop in.
    const int fine = game.land.rails().grid().fine();
    Dict& kept = start["built"].dict();
    for (Value& here : kept["cells"].list()) {
        List& cell = here.list();
        cell[0] = cell[0].integer() + rows;
        cell[1] = cell[1].integer() + cols;
        if (fine == 1) continue;
        for (Value& one : cell[2].list()) {
            if (one.kind() != Value::Kind::DICT || one.find("stop") == nullptr) continue;
            const Cell stop = one["stop"].cell();
            one.dict().set("stop", Cell{stop.row + (fine - 1) * rows, stop.col + (fine - 1) * cols});
        }
    }
    if (kept.find("rails") != nullptr)
        for (Value& here : kept["rails"].dict()["cells"].list()) {
            List& cell = here.list();
            cell[0] = cell[0].integer() + rows * fine;
            cell[1] = cell[1].integer() + cols * fine;
        }
    Constructions built(land, start.at("built"));
    for (const Building& one : more)
        if (!built.why_not(one)) built.build(one);
    start.set("built", built.start());
    game.tell([&](const Module& part) { part.moved(start, move); });
    return std::move(start);
}

}  // namespace rail
