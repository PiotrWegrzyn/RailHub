// Everything that stands in gardens, on squares and along the roads of towns, by number: each look of each
// kind has a model of its own, called by the kind and the look, "well_0".
#pragma once

#include <map>
#include <string>
#include <vector>

#include "../value.hpp"

namespace rail::streets {

// Something in a garden, park, square or market.
struct Thing {
    int model = 0;  // of its first look, those of the others after it
    int looks = 0;
    int first_age = 0, last_age = 0;  // the ages of the streets it belongs to
    int ways = 6;                     // how many ways turned it looks different
    bool front = false;               // it has a front, which never turns away from the viewer
    bool tall = false;                // it hides a building behind it
};

// Someone or something that goes along the roads.
struct Passer {
    int model = 0;
    int looks = 0;
    double ahead = 0.0, aside = 0.0;  // how far it reaches from its middle, in metres
};

// A tree or a bush of the map that stands on plots too.
struct Tree {
    int number = 0;
    int looks = 0;
    bool tall = false;
};

struct Things {
    Things();

    std::vector<std::string> models;  // what each is called
    std::map<std::string, Thing, std::less<>> plots;
    std::map<std::string, Passer, std::less<>> passers;
    std::map<std::string, Tree, std::less<>> trees;
    std::vector<std::string> tree_names;
    std::map<std::string, int, std::less<>> lamps;      // "gas", "swan"…
    std::map<std::string, int, std::less<>> crossings;  // what closes a road at a level crossing: "gates", "cross"…
    std::map<std::string, int, std::less<>> huts;       // and who minds it

private:
    int add(const std::string& kind, int looks = 1);
};
const Things& things();

// What stands on some part of the map: by the number of its model where each thing stands, in metres on the map,
// and the way it faces, in degrees; and by the number of its kind where each tree stands and a number from 0 to 1 to
// pick its look by. Three numbers for each.
struct Standing {
    std::vector<Floats> things, trees;

    Standing();
    void thing(int model, double x, double y, double way);
    void tree(int kind, double x, double y, double look);
};

}  // namespace rail::streets
