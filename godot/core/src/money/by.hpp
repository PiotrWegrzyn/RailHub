// Something kept for each good, need, kind of building or the like: an array read by the name itself.
#pragma once

#include <array>
#include <vector>

#include "../names.gen.hpp"

namespace rail {

template <class E, class T>
class By {
public:
    By() : held_{} {}
    explicit By(const T& all) { held_.fill(all); }
    // From a table keyed by name; what it leaves out stays as `rest`.
    template <class Turn>
    By(const Value& read, const T& rest, Turn turn) {
        held_.fill(rest);
        for (const auto& [name, value] : read.dict()) (*this)[named<E>(name)] = turn(value);
    }

    T& operator[](E one) { return held_[static_cast<std::size_t>(one)]; }
    const T& operator[](E one) const { return held_[static_cast<std::size_t>(one)]; }

private:
    std::array<T, static_cast<std::size_t>(count_of<E>)> held_;
};

// The names in a list of a table.
template <class E>
std::vector<E> names_in(const Value& read) {
    std::vector<E> found;
    for (const Value& one : read.list()) found.push_back(named<E>(one.text()));
    return found;
}

}  // namespace rail
