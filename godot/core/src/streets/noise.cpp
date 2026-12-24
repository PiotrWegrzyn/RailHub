#include "noise.hpp"

#include <vector>

#include "../building/dice.hpp"

namespace rail::streets {

double table_hash(std::int64_t a, std::int64_t b, std::int64_t seed) {
    constexpr std::int64_t SIZE = 1024;
    // The table of numpy's default_rng(5), which takes one number for a seed as it takes that and nought.
    static const std::vector<float> TABLE = [] {
        Dice dice(Cell{5, 0});
        std::vector<float> found(SIZE * SIZE);
        for (float& one : found) one = static_cast<float>(dice.next());
        return found;
    }();
    const std::int64_t row = (b * 7 + seed * 131) & (SIZE - 1), column = (a * 13 + seed * 71) & (SIZE - 1);
    return TABLE[static_cast<std::size_t>(row * SIZE + column)];
}

}  // namespace rail::streets
