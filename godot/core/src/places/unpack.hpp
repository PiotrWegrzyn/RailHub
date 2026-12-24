// Opens what zlib and numpy packed, with no library, so that the maps are read as the Python game keeps them.
#pragma once

#include <cstdint>
#include <map>
#include <string>
#include <string_view>
#include <vector>

namespace rail::places {

// What zlib.compress was given.
std::string inflated(std::string_view packed);

// An array as numpy.save wrote it.
struct Array {
    char kind = 0;  // f, i or u for numbers, U for text
    std::size_t wide = 0;  // how many bytes each of them takes
    std::vector<std::size_t> shape;
    std::string bytes;

    template <class T>
    std::vector<T> numbers() const;
    std::vector<std::u32string> texts() const;
};

using Arrays = std::map<std::string, Array, std::less<>>;
// The arrays of an .npz file by their names.
Arrays arrays_in(std::string_view npz);

}  // namespace rail::places
