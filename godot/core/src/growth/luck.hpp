// The draws growth makes, the same as numpy.random.Generator (PCG64) makes from the same state, so that a check
// can have this game and the Python one draw the same lots. All of growth's draws come from one of these.
#pragma once

#include <cstdint>
#include <vector>

#include "../building/dice.hpp"

namespace rail {

class Luck : public Dice {
public:
    using Dice::Dice;
    explicit Luck(std::uint32_t seed);  // default_rng(seed)
    explicit Luck(const Value& state);
    // {"state": [four numbers of 32 bits, the highest first], "step": [the same], "left": a number of 32 bits or null}
    Value value() const;

    float next_float();                               // random(dtype=float32)
    int binomial(std::int64_t tries, double chance);
    std::int64_t poisson(double mean);
    std::vector<int> permutation(int count);
    std::vector<int> some_of(int count, int many);    // choice(count, many, replace=False)
    // choice(len(chances), many, replace=False, p=chances); the chances add up to one.
    std::vector<int> some_of(const std::vector<double>& chances, int many);
    int one_of(const std::vector<double>& chances);   // choice(len(chances), p=chances)
};

}  // namespace rail
