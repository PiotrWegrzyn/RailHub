#include "layouts.hpp"

#include <algorithm>
#include <map>

#include "../tables.hpp"

namespace rail::streets {

namespace {

constexpr std::array<std::string_view, FILLERS> NAMES = {"",          "lawn", "setts",  "garden", "vegetables",
                                                         "riverside", "park", "square", "market"};

Layout read_layout(const std::string& name, const Value& read) {
    Layout found{.name = name};
    for (const auto& [kind, often] : read["often"].dict())
        found.often[static_cast<std::size_t>(filler_of(kind))] = often.real();
    found.sixths = static_cast<int>(read["sixths"].integer());
    found.first_age = static_cast<int>(read["ages"][0].integer());
    found.last_age = static_cast<int>(read["ages"][1].integer());
    found.gate = read["gate"].truth();
    found.star = read["star"].truth();
    found.middle = read["middle"].truth();
    for (const Value& one : read["puts"].list()) {
        Put put{.out = one[1].real(),
                .across = one[2].real(),
                .often = one[4].real(),
                .strays = one[5].real(),
                .down = one[6].real()};
        for (const Value& what : one[0].list()) put.what.push_back(what.text());
        if (one[3]) put.turn = static_cast<int>(one[3].integer());
        if (one[7]) put.like = static_cast<int>(one[7].integer());
        found.puts.push_back(std::move(put));
    }
    return found;
}

}  // namespace

Filler filler_of(std::string_view name) {
    const auto found = std::ranges::find(NAMES, name);
    if (found == NAMES.end()) throw Wrong("No sixth holds \"" + std::string(name) + "\"");
    return static_cast<Filler>(found - NAMES.begin());
}

std::string_view name_of(Filler one) { return NAMES[static_cast<std::size_t>(one)]; }

Floor floor_of(Filler one) {
    static const auto GROUNDS = [] {
        std::array<Floor, FILLERS> found{};
        for (const auto& [name, ground] : table("streets", "scenery")["PLOT_GROUND"].dict())
            if (ground)
                found[static_cast<std::size_t>(filler_of(name))] = ground.text() == "lawn" ? Floor::LAWN : Floor::PAVING;
        return found;
    }();
    return GROUNDS[static_cast<std::size_t>(one)];
}

Layouts::Layouts() {
    const Value& read = table("streets", "plot_layouts");
    const auto add = [&](const char* title) {
        for (const auto& [name, one] : read[title].dict()) all.push_back(read_layout(name, one));
        return static_cast<int>(all.size());
    };
    fences = add("LAYOUTS");
    partings = add("FENCES");
    add("PARTINGS");
    std::map<std::vector<std::string>, int> salts;
    for (Layout& one : all)
        for (Put& put : one.puts) put.salt = salts.try_emplace(put.what, static_cast<int>(salts.size())).first->second;
}

int Layouts::find(const std::string& name, int from, int to) const {
    for (int i = from; i < to; ++i)
        if (all[static_cast<std::size_t>(i)].name == name) return i;
    return -1;
}

int Layouts::fence(const std::string& name) const { return find(name, fences, partings); }
int Layouts::parting(const std::string& name) const { return find(name, partings, static_cast<int>(all.size())); }

const Layouts& layouts() {
    static const Layouts found;
    return found;
}

}  // namespace rail::streets
