// Goods, kinds of building, needs and the like by name: the enums of the Python game (names.gen.hpp)
// and the words the player reads for each.
#pragma once

#include <iterator>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "value.hpp"

namespace rail {

template <class E>
struct Names;

template <class E>
constexpr int count_of = static_cast<int>(std::size(Names<E>::VALUES));

template <class E>
std::string name_of(E one) {
    constexpr auto& values = Names<E>::VALUES;
    const int value = static_cast<int>(one);
    if (value >= 0 && value < count_of<E> && values[value] == value) return Names<E>::TEXTS[value];
    for (int i = 0; i < count_of<E>; ++i)
        if (values[i] == value) return Names<E>::TEXTS[i];
    throw Wrong("No name for " + std::to_string(value));
}

template <class E>
std::optional<E> find_named(std::string_view text) {
    static const auto places = [] {
        std::unordered_map<std::string_view, int> found;
        for (int i = 0; i < count_of<E>; ++i) found.emplace(Names<E>::TEXTS[i], Names<E>::VALUES[i]);
        return found;
    }();
    const auto found = places.find(text);
    if (found == places.end()) return std::nullopt;
    return static_cast<E>(found->second);
}

template <class E>
E named(std::string_view text) {
    if (const auto found = find_named<E>(text)) return *found;
    throw Wrong("There is no \"" + std::string(text) + "\"");
}

template <class E>
std::vector<E> all_of() {
    std::vector<E> found;
    for (const int value : Names<E>::VALUES) found.push_back(static_cast<E>(value));
    return found;
}

}  // namespace rail
