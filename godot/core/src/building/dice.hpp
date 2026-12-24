// The random numbers numpy's default_rng gives for a cell or a few numbers (SeedSequence and PCG64), so
// that what is picked at random is what the Python game picks.
#pragma once

#include <array>
#include <cstdint>
#include <optional>
#include <span>
#include <utility>

#include "../value.hpp"

namespace rail {

class Dice {
public:
    explicit Dice(Cell seed)
        : Dice(std::span<const std::uint32_t>(
              std::array{static_cast<std::uint32_t>(seed.row), static_cast<std::uint32_t>(seed.col)})) {}

    explicit Dice(std::span<const std::uint32_t> seed) {
        std::uint32_t factor = 0x43b0d7e5;
        const auto hashed = [&](std::uint32_t value) {
            value ^= factor;
            factor *= 0x931e8875;
            value *= factor;
            return value ^ value >> 16;
        };
        const auto mix_in = [&](std::uint32_t& into, std::uint32_t value) {
            const std::uint32_t mixed = 0xca01f9dd * into - 0x4973f715 * hashed(value);
            into = mixed ^ mixed >> 16;
        };
        std::array<std::uint32_t, 4> pool{};
        for (std::size_t i = 0; i < pool.size(); ++i) pool[i] = hashed(i < seed.size() ? seed[i] : 0);
        for (std::size_t from = 0; from < pool.size(); ++from)
            for (std::size_t to = 0; to < pool.size(); ++to)
                if (from != to) mix_in(pool[to], pool[from]);
        for (std::size_t i = pool.size(); i < seed.size(); ++i)
            for (std::uint32_t& one : pool) mix_in(one, seed[i]);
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

    double next() { return static_cast<double>(bits() >> 11) * 0x1p-53; }  // from 0 up to 1

    std::uint32_t below(std::uint32_t count) {  // a whole number from 0
        if (count <= 1) return 0;
        std::uint64_t scaled = static_cast<std::uint64_t>(half()) * count;
        const std::uint32_t uneven = -count % count;
        while (static_cast<std::uint32_t>(scaled) < uneven) scaled = static_cast<std::uint64_t>(half()) * count;
        return static_cast<std::uint32_t>(scaled >> 32);
    }

protected:
    Dice() = default;  // for a state read back

    __extension__ using Wide = unsigned __int128;
    static Wide wide(std::uint64_t high, std::uint64_t low) { return static_cast<Wide>(high) << 64 | low; }
    void turn() { state_ = state_ * wide(2549297995355413924u, 4865540595714422341u) + step_; }
    std::uint64_t bits() {
        turn();
        const auto high = static_cast<std::uint64_t>(state_ >> 64), low = static_cast<std::uint64_t>(state_);
        const std::uint64_t mixed = high ^ low, by = high >> 58;
        return mixed >> by | mixed << (-by & 63);
    }
    std::uint32_t half() {  // of 64 bits, the lower first
        if (left_) return *std::exchange(left_, std::nullopt);
        const std::uint64_t both = bits();
        left_ = static_cast<std::uint32_t>(both >> 32);
        return static_cast<std::uint32_t>(both);
    }

    Wide state_ = 0, step_ = 0;
    std::optional<std::uint32_t> left_;
};

}  // namespace rail
