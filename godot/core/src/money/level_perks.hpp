// What is special about a tile's level on a board, in words for its card: an era, an engine for sale,
// a bridge, new buyers, the buildings a supply level puts up (railroads.sim.level_perks).
#pragma once

#include <optional>
#include <string>
#include <vector>

#include "boards.hpp"

namespace rail {

struct LevelPerk {
    Perk kind;
    std::string text;
};

// The share of its base a tile's next level adds over this one, and how many times its base the
// tile makes or is wanted at a level.
double level_step(Board board, GoodsTile tile, int level);
double level_factor(Board board, GoodsTile tile, int entry, int level);

std::string era_news(int era);
std::string era_text(int era);

const std::vector<LevelPerk>& perks(Board board, GoodsTile tile, int level);  // the biggest first
std::string level_line(Board board, GoodsTile tile, int level);

// The buyers a demand tile opens.
struct Unlock {
    int level;
    Need need;
    std::string text;
};
std::vector<int> unlock_levels(GoodsTile tile);
std::string opened_at(GoodsTile tile, int level);
std::optional<Unlock> next_unlock(GoodsTile tile, int level);  // none within the next two levels

// How many buildings a supply level puts up, and of which kinds with the odds set for each, none for those
// that can't be ordered now.
int puts_up(GoodsTile tile, int level);
Dict supply_odds(GoodsTile tile, int level, const By<BuildingKind, bool>& orderable);

}  // namespace rail
