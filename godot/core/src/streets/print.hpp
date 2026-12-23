// A number that comes out another as soon as anything counted into it does: it tells whether what a cell
// shows has to be looked at again.
#pragma once

#include <bit>
#include <concepts>
#include <cstdint>

namespace rail::streets {

class Print {
public:
    void add(std::floating_point auto one) { mix(std::bit_cast<std::uint64_t>(static_cast<double>(one))); }
    template <class T>
        requires(std::integral<T> || std::is_enum_v<T>)
    void add(T one) {
        mix(static_cast<std::uint64_t>(one));
    }
    std::uint64_t number() const { return held_; }

private:
    void mix(std::uint64_t one) {
        held_ = (held_ ^ one) * 0xFF51AFD7ED558CCDull;
        held_ ^= held_ >> 32;
    }

    std::uint64_t held_ = 0x9E3779B97F4A7C15ull;
};

}  // namespace rail::streets
