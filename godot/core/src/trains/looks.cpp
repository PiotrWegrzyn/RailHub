#include "looks.hpp"

#include <array>
#include <bit>
#include <cstdint>
#include <cstring>

#include "../tables.hpp"

namespace rail {

namespace {

// BLAKE2b of 8 bytes, as Python's hashlib makes it, of a text of at most a block.
std::uint64_t digest(std::string_view text) {
    static constexpr std::array<std::uint64_t, 8> START = {
        0x6a09e667f3bcc908, 0xbb67ae8584caa73b, 0x3c6ef372fe94f82b, 0xa54ff53a5f1d36f1,
        0x510e527fade682d1, 0x9b05688c2b3e6c1f, 0x1f83d9abfb41bd6b, 0x5be0cd19137e2179};
    static constexpr unsigned char ORDER[10][16] = {
        {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15}, {14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3},
        {11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4}, {7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8},
        {9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13}, {2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9},
        {12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11}, {13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10},
        {6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5}, {10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0}};
    static constexpr std::uint64_t SIZE = 8;
    std::array<std::uint64_t, 16> block{};
    std::memcpy(block.data(), text.data(), std::min(text.size(), sizeof block));
    std::array<std::uint64_t, 16> v{};
    const std::uint64_t first = START[0] ^ 0x01010000 ^ SIZE;
    for (std::size_t k = 0; k < 8; ++k) v[k] = k == 0 ? first : START[k];
    for (std::size_t k = 0; k < 8; ++k) v[8 + k] = START[k];
    v[12] ^= text.size();
    v[14] = ~v[14];
    const auto mix = [&](std::size_t a, std::size_t b, std::size_t c, std::size_t d, std::uint64_t x, std::uint64_t y) {
        v[a] += v[b] + x;
        v[d] = std::rotr(v[d] ^ v[a], 32);
        v[c] += v[d];
        v[b] = std::rotr(v[b] ^ v[c], 24);
        v[a] += v[b] + y;
        v[d] = std::rotr(v[d] ^ v[a], 16);
        v[c] += v[d];
        v[b] = std::rotr(v[b] ^ v[c], 63);
    };
    for (std::size_t round = 0; round < 12; ++round) {
        const auto* at = ORDER[round % 10];
        for (std::size_t k = 0; k < 4; ++k) mix(k, 4 + k, 8 + k, 12 + k, block[at[2 * k]], block[at[2 * k + 1]]);
        for (std::size_t k = 0; k < 4; ++k)
            mix(k, 4 + (k + 1) % 4, 8 + (k + 2) % 4, 12 + (k + 3) % 4, block[at[8 + 2 * k]], block[at[9 + 2 * k]]);
    }
    return first ^ v[0] ^ v[8];
}

}  // namespace

int look_of(const Engine& engine, std::string_view name) {
    const Value* others = table("windows", "LIVERIES").find(engine.name);
    if (others == nullptr) return 0;
    // Python reads the bytes with the highest first.
    std::uint64_t little = digest(name), big = 0;
    for (int k = 0; k < 8; ++k, little >>= 8) big = big << 8 | (little & 0xff);
    double roll = static_cast<double>(big) / 18446744073709551616.0;
    int look = 0;
    for (const Value& one : others->list()) {
        ++look;
        if (roll < one[1].real()) return look;
        roll -= one[1].real();
    }
    return 0;
}

std::vector<std::string> looks_of(const Engine& engine) {
    std::vector<std::string> found;
    if (const Value* others = table("windows", "LIVERIES").find(engine.name))
        for (const Value& one : others->list()) found.push_back(one[0].text());
    return found;
}

}  // namespace rail
