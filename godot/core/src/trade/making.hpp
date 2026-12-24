// What one kind of building in one cell makes of what it has in a month, and how satisfied it is with
// what it got: asked for any building with any goods, and by the month's trade for all of them
// (railroads.sim.economy, trade).
#pragma once

#include <utility>
#include <vector>

#include "kinds.hpp"

namespace rail {

using Stock = By<Need, double>;

// What a works makes of its stock if all of it goes, and what each thing it makes takes of the stock.
struct Made {
    Amounts<Good> goods;
    std::vector<std::pair<Good, Amounts<Need>>> uses;
};
Made made_of(const Making& making, double count, const Stock& stock);

// How many times more of each of its goods a building living off the land makes for so much of one
// of its boosts, of what so many of them want in all: 0 for no more.
double lift_of(const KindYear& rules, Need boost, double got, double count);

// What so many buildings of a kind must get and got of it, by how much each need matters, and how many
// of their bonus goods came, each counted by the part of it that did.
struct Fed {
    double needed = 0.0;
    double got = 0.0;
    double bonus = 0.0;
};
// `more` is what each of them takes besides its kind's own needs, as ports do.
Fed fed_by(const KindYear& rules, BuildingKind kind, double count, const Stock& received,
           const Amounts<Need>& more = {});

// How satisfied they are, from 0 up and past 1 with bonus goods: what they got and gave away of all they
// must get and can make, and nothing to go by counts as all of it.
double satisfaction_of(const Fed& fed, double gave, double could_make);

// How such a share is told of: "unsatisfied", "short", "content" or "thriving".
Satisfaction mood_of(double share);

bool hungers(BuildingKind kind);  // homes, to which without any food nothing else counts

double work_made(BuildingKind kind);  // for the homes around, by one building in a month it is satisfied

}  // namespace rail
