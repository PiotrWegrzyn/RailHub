#include "things.hpp"

#include "../tables.hpp"

namespace rail::streets {

Things::Things() {
    const Value& read = table("streets", "plot_layouts");
    for (const auto& [kind, one] : read["PASSERS"].dict()) {
        const int looks = static_cast<int>(one["looks"].integer());
        passers[kind] = {add(kind, looks), looks, one["ahead"].real(), one["aside"].real()};
    }
    for (const auto& [kind, one] : read["THINGS"].dict()) {
        const int looks = static_cast<int>(one["looks"].integer());
        // The gardener's barrow is not the one a coster sells from in the street.
        plots[kind] = {.model = add(passers.contains(kind) ? "garden_" + kind : kind, looks),
                       .looks = looks,
                       .first_age = static_cast<int>(one["ages"][0].integer()),
                       .last_age = static_cast<int>(one["ages"][1].integer()),
                       .ways = static_cast<int>(one["ways"].integer()),
                       .front = one["front"].truth(),
                       .tall = one["tall"].truth()};
    }
    for (const auto& [kind, one] : read["NATURE"].dict()) {
        trees[kind] = {static_cast<int>(tree_names.size()), static_cast<int>(one["looks"].integer()), one["tall"].truth()};
        tree_names.push_back(kind);
    }
    lamps["gas"] = add("lamp_gas");
    for (const auto& [age, kind] : table("streets", "kerbside")["LAMPS"].dict())
        if (kind && !lamps.contains(kind.text())) lamps[kind.text()] = add("lamp_" + kind.text());
    for (const auto& [age, look] : table("streets", "crossings")["LOOKS"].dict())
        if (!huts.contains(look.text())) {
            crossings[look.text()] = add("crossing_" + look.text());
            huts[look.text()] = add("hut_" + look.text());
        }
    crossings["cross"] = add("crossing_cross");
}

int Things::add(const std::string& kind, int looks) {
    const int first = static_cast<int>(models.size());
    for (int look = 0; look < looks; ++look) models.push_back(kind + "_" + std::to_string(look));
    return first;
}

const Things& things() {
    static const Things found;
    return found;
}

Standing::Standing() : things(streets::things().models.size()), trees(streets::things().tree_names.size()) {}

void Standing::thing(int model, double x, double y, double way) {
    for (const double part : {x, y, way}) things[static_cast<std::size_t>(model)].push_back(static_cast<float>(part));
}

void Standing::tree(int kind, double x, double y, double look) {
    for (const double part : {x, y, look}) trees[static_cast<std::size_t>(kind)].push_back(static_cast<float>(part));
}

}  // namespace rail::streets
