// The random numbers numpy's default_rng gives for a cell (SeedSequence and PCG64), so that what is
// picked at random is what the Python game picks.
#pragma once

#include <array>
#include <cstdint>

#include "../value.hpp"

namespace rail {

class Dice {
public:
    explicit Dice(Cell seed) {
        std::uint32_t factor = 0x43b0d7e5;
        const auto hashed = [&](std::uint32_t value) {
            value ^= factor;
            factor *= 0x931e8875;
            value *= factor;
            return value ^ value >> 16;
        };
        std::array<std::uint32_t, 4> pool{static_cast<std::uint32_t>(seed.row), static_cast<std::uint32_t>(seed.col)};
        for (auto& one : pool) one = hashed(one);
        for (std::size_t from = 0; from < pool.size(); ++from)
            for (std::size_t to = 0; to < pool.size(); ++to)
                if (from != to) {
                    const std::uint32_t mixed = 0xca01f9dd * pool[to] - 0x4973f715 * hashed(pool[from]);
                    pool[to] = mixed ^ mixed >> 16;
                }
        std::array<std::uint64_t, 4> words{};
        factor = 0x8b51f9dd;
        for (std::size_t i = 0; i < 8; ++i) {
            std::uint32_t value = pool[i % 4] ^ factor;
            factor *= 0x58f38ded;
            value *= factor;
            value ^= value >> 16;
            words[i / 2] |= static_cast<std::uint64_t>(value) << (i % 2 * 32);
        }
        step_ = (wide(words[2], words[3]) << 1) | 1;
        turn();
        state_ += wide(words[0], words[1]);
        turn();
    }

    double next() {  // from 0 up to 1
        turn();
        const auto high = static_cast<std::uint64_t>(state_ >> 64), low = static_cast<std::uint64_t>(state_);
        const std::uint64_t mixed = high ^ low, by = high >> 58;
        return static_cast<double>((mixed >> by | mixed << (-by & 63)) >> 11) * 0x1p-53;
    }

private:
    __extension__ using Wide = unsigned __int128;
    static Wide wide(std::uint64_t high, std::uint64_t low) { return static_cast<Wide>(high) << 64 | low; }
    void turn() { state_ = state_ * wide(2549297995355413924u, 4865540595714422341u) + step_; }

    Wide state_ = 0, step_ = 0;
};

}  // namespace rail
