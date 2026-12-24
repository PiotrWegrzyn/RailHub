// History: what the world's years bring and what each changes in what buildings want, make and earn
// (railroads.sim.events). Nothing here belongs to one game.
#pragma once

#include <string>
#include <utility>
#include <vector>

#include "../money/boards.hpp"

namespace rail {

struct Event {
    int year = 0;
    int month = 0;  // its news comes in, January as 0
    int years = 0;  // it lasts, 0 for good
    std::string title, story;
    std::vector<std::pair<Need, double>> wants;
    double rest = 1.0;
    bool homes_only = false;
    std::vector<std::pair<std::pair<BuildingKind, Need>, double>> kind_wants, adds;
    std::vector<std::pair<Good, double>> makes, prices, travels;
    double pilgrims = 1.0;
    bool east_only = false;
    bool war = false;
    int towers_fall = 0;
    std::vector<BuildingKind> ends_orders;  // which supply levels put up no more of
    bool big = false;  // stops the game until the player has read its news

    bool lasts(int in_year) const { return in_year >= year && (years == 0 || in_year < year + years); }
    double factor(BuildingKind kind, Need need) const;  // of a need a kind wants while it lasts
    std::vector<std::string> changes() const;           // what it changes, a line each
};

const std::vector<Event>& events();
int pilgrim_months();
bool orders_ended(BuildingKind kind, int year);
bool in_eastern_bloc(const Value& bounds);

bool is_home(BuildingKind kind);
bool uses_up(BuildingKind kind);  // needs goods and neither works nor makes any

// How many times as much of a need a kind of building takes in a year as its needs say: by the
// demand tiles alone, and with what events make of it.
double rise_of(const Boards& boards, BuildingKind kind, Need need, int year);
double want_factor(const Boards& boards, BuildingKind kind, Need need, int year, bool east);
// What a kind wants in a year only while an event lasts.
std::vector<std::pair<Need, double>> added_needs(BuildingKind kind, int year);
// How many times as much of a good is made, earns, and as many travellers set out, in a year.
double make_factor(const Boards& boards, Good good, int year);
double history_price(Good good, int year);
double travel_factor(const Boards& boards, Good good, int year);
int military_growth(int year);  // how many times as fast the military grows

}  // namespace rail
