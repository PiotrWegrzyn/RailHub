// What the windows and the map ask of the trains and do with them.

#include "trains.hpp"

namespace rail {

void Trains::enter(Api& api) {
    enter_questions(api);
    enter_actions(api);
}

void Trains::enter_questions(Api& api) {
    api.question("note_trains", [this](const Args&) -> Value {
        Dict found;
        for (const auto& train : trains_) {
            const auto at = spot(*train);
            found.set(train->name,
                      Dict{{"status", train->status},
                           {"at", at ? Value(List{List{at->at.x, at->at.y}, List{at->way.x, at->way.y}}) : Value()},
                           {"along", train->along},
                           {"way", train->path ? train->path->length() : 0.0},
                           {"cleared", train->cleared},
                           {"claims", listed(train->claims,
                                             [&](const Claim& one) {
                                                 return List{network_.grid().cell(one.pass.cell), one.pass.start, one.pass.end, one.soft, one.pass.lane};
                                             })},
                           {"length", train->length()},
                           {"waiting", train->waiting},
                           {"asked", train->asked},
                           {"pace", train->pace},
                           {"heading", train->heading},
                           {"arrivals", train->arrivals},
                           {"cars", listed(train->cars(), [](const Car& car) { return List{name_of(car.good), car.load, car.tare}; })},
                           {"takings", train->takings},
                           {"last_round", train->last_round ? Value(*train->last_round) : Value()},
                           {"leg", train->leg}});
        }
        return found;
    });
}

void Trains::enter_actions(Api&) {}

}  // namespace rail
