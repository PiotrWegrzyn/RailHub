#include "unpack.hpp"

#include <algorithm>
#include <array>
#include <cctype>
#include <cstring>
#include <optional>
#include <utility>

#include "../value.hpp"

namespace rail::places {

namespace {

[[noreturn]] void broken() { throw Wrong("A packed file is broken"); }

template <class T>
T read(std::string_view bytes, std::size_t at) {
    if (at + sizeof(T) > bytes.size()) broken();
    T found;
    std::memcpy(&found, bytes.data() + at, sizeof(T));
    return found;
}

// ---- deflate (RFC 1951)

class Bits {
public:
    explicit Bits(std::string_view from) : from_(from) {}

    int take(int count) {  // the lowest first
        while (held_ < count) {
            if (at_ >= from_.size()) broken();
            bits_ |= static_cast<std::uint32_t>(static_cast<std::uint8_t>(from_[at_++])) << held_;
            held_ += 8;
        }
        const int found = static_cast<int>(bits_ & ((1u << count) - 1));
        bits_ >>= count;
        held_ -= count;
        return found;
    }

    // As they lie, from the next whole byte on, after their number and the same turned over.
    std::string_view take_plain() {
        bits_ = 0;
        held_ = 0;
        const std::size_t count = read<std::uint16_t>(from_, at_), from = at_ + 4;
        if (from + count > from_.size()) broken();
        at_ = from + count;
        return from_.substr(from, count);
    }

private:
    std::string_view from_;
    std::size_t at_ = 0;
    std::uint32_t bits_ = 0;
    int held_ = 0;
};

// Codes told by their lengths alone: those as long follow each other, the shorter come first.
class Codes {
public:
    static constexpr std::size_t LONGEST = 15;

    explicit Codes(const std::vector<int>& lengths) {
        for (std::size_t length = 1; length <= LONGEST; ++length)
            for (std::size_t symbol = 0; symbol < lengths.size(); ++symbol)
                if (lengths[symbol] == static_cast<int>(length)) {
                    ++count_[length];
                    symbols_.push_back(static_cast<int>(symbol));
                }
    }

    int read(Bits& bits) const {
        int code = 0, first = 0, before = 0;
        for (std::size_t length = 1; length <= LONGEST; ++length) {
            code |= bits.take(1);
            if (code < first + count_[length]) return symbols_[static_cast<std::size_t>(before + code - first)];
            before += count_[length];
            first = (first + count_[length]) << 1;
            code <<= 1;
        }
        broken();
    }

private:
    std::array<int, LONGEST + 1> count_{};
    std::vector<int> symbols_;
};

struct Block {
    Codes letters, distances;
};

const Block& usual_block() {
    static const Block BLOCK = [] {
        std::vector<int> letters(288, 8);
        std::fill(letters.begin() + 144, letters.begin() + 256, 9);
        std::fill(letters.begin() + 256, letters.begin() + 280, 7);
        return Block{Codes(letters), Codes(std::vector<int>(30, 5))};
    }();
    return BLOCK;
}

// The lengths of a block's codes, packed with codes of their own.
Block read_block(Bits& bits) {
    static constexpr std::array ORDER = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
    const int letters = bits.take(5) + 257, distances = bits.take(5) + 1, given = bits.take(4) + 4;
    std::vector<int> own(ORDER.size(), 0);
    for (int i = 0; i < given; ++i) own[static_cast<std::size_t>(ORDER[static_cast<std::size_t>(i)])] = bits.take(3);
    const Codes codes(own);
    std::vector<int> lengths;
    const auto all = static_cast<std::size_t>(letters + distances);
    while (lengths.size() < all) {
        const int symbol = codes.read(bits);
        if (symbol < 16) {
            lengths.push_back(symbol);
            continue;
        }
        if (symbol == 16 && lengths.empty()) broken();
        const int again = symbol == 16 ? lengths.back() : 0;
        const int times = symbol == 16 ? 3 + bits.take(2) : symbol == 17 ? 3 + bits.take(3) : 11 + bits.take(7);
        lengths.insert(lengths.end(), static_cast<std::size_t>(times), again);
    }
    if (lengths.size() > all) broken();
    return {Codes({lengths.begin(), lengths.begin() + letters}), Codes({lengths.begin() + letters, lengths.end()})};
}

// Letters, and how far back and how long to copy what came before.
void unpack_block(Bits& bits, const Block& block, std::string& out) {
    static constexpr int END = 256;
    static constexpr std::array LENGTHS = {3,  4,  5,  6,  7,  8,  9,  10, 11,  13,  15,  17,  19,  23, 27,
                                           31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258};
    static constexpr std::array MORE_LENGTH = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2,
                                               2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0};
    static constexpr std::array DISTANCES = {1,   2,   3,   4,   5,   7,    9,    13,   17,   25,   33,   49,   65,    97,    129,
                                             193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577};
    static constexpr std::array MORE_DISTANCE = {0, 0, 0, 0, 1, 1, 2, 2,  3,  3,  4,  4,  5,  5,  6,
                                                 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};
    for (int symbol; (symbol = block.letters.read(bits)) != END;) {
        if (symbol < END) {
            out.push_back(static_cast<char>(symbol));
            continue;
        }
        const auto longer = static_cast<std::size_t>(symbol - END - 1);
        const int length = LENGTHS.at(longer) + bits.take(MORE_LENGTH.at(longer));
        const auto further = static_cast<std::size_t>(block.distances.read(bits));
        const auto back = static_cast<std::size_t>(DISTANCES.at(further) + bits.take(MORE_DISTANCE.at(further)));
        if (back > out.size()) broken();
        for (int i = 0; i < length; ++i) out.push_back(out[out.size() - back]);
    }
}

std::string unpacked(std::string_view deflated) {
    Bits bits(deflated);
    std::string out;
    for (bool last = false; !last;) {
        last = bits.take(1) == 1;
        switch (bits.take(2)) {
            case 0: out += bits.take_plain(); break;
            case 1: unpack_block(bits, usual_block(), out); break;
            case 2: unpack_block(bits, read_block(bits), out); break;
            default: broken();
        }
    }
    return out;
}

// ---- numpy's files

// What stands between two marks in the few words about an array ahead of it.
std::string_view between(std::string_view about, std::string_view from, std::string_view to) {
    const std::size_t start = about.find(from);
    if (start == std::string_view::npos) broken();
    const std::size_t end = about.find(to, start + from.size());
    if (end == std::string_view::npos) broken();
    return about.substr(start + from.size(), end - start - from.size());
}

Array array_in(std::string_view npy) {
    const std::size_t ahead = 10, length = read<std::uint16_t>(npy, 8);
    const std::string_view about = npy.substr(ahead, length);
    if (between(about, "'fortran_order': ", ",") != "False") throw Wrong("An array lies column by column");
    const std::string_view type = between(about, "'descr': '", "'"), shape = between(about, "'shape': (", ")");
    Array found;
    found.kind = type[1];
    found.wide = static_cast<std::size_t>(std::stoi(std::string(type.substr(2)))) * (found.kind == 'U' ? sizeof(char32_t) : 1);
    std::optional<std::size_t> side;
    for (const char one : shape)
        if (std::isdigit(static_cast<unsigned char>(one)))
            side = side.value_or(0) * 10 + static_cast<std::size_t>(one - '0');
        else if (side)
            found.shape.push_back(*std::exchange(side, std::nullopt));
    if (side) found.shape.push_back(*side);
    found.bytes = npy.substr(ahead + length);
    return found;
}

template <class From, class To>
std::vector<To> numbers_of(const std::string& bytes) {
    std::vector<To> found(bytes.size() / sizeof(From));
    for (std::size_t i = 0; i < found.size(); ++i) found[i] = static_cast<To>(read<From>(bytes, i * sizeof(From)));
    return found;
}

}  // namespace

std::string inflated(std::string_view packed) { return unpacked(packed.substr(2)); }

template <class T>
std::vector<T> Array::numbers() const {
    if (kind == 'f') return wide == 4 ? numbers_of<float, T>(bytes) : numbers_of<double, T>(bytes);
    if (kind == 'u') return wide == 1 ? numbers_of<std::uint8_t, T>(bytes) : numbers_of<std::uint16_t, T>(bytes);
    if (kind != 'i') throw Wrong("An array holds no numbers");
    switch (wide) {
        case 2: return numbers_of<std::int16_t, T>(bytes);
        case 4: return numbers_of<std::int32_t, T>(bytes);
        case 8: return numbers_of<std::int64_t, T>(bytes);
        default: throw Wrong("An array holds numbers of an unknown size");
    }
}
template std::vector<std::uint8_t> Array::numbers() const;
template std::vector<std::int16_t> Array::numbers() const;
template std::vector<std::size_t> Array::numbers() const;
template std::vector<std::int64_t> Array::numbers() const;
template std::vector<double> Array::numbers() const;

std::vector<std::u32string> Array::texts() const {
    if (kind != 'U') throw Wrong("An array holds no text");
    std::vector<std::u32string> found;
    for (std::size_t from = 0; from < bytes.size(); from += wide) {
        std::u32string& text = found.emplace_back();
        for (std::size_t at = from; at < from + wide; at += sizeof(char32_t))
            if (const auto letter = read<char32_t>(bytes, at)) text += letter;
    }
    return found;
}

Arrays arrays_in(std::string_view npz) {
    const std::size_t end = npz.rfind("PK\5\6");
    if (end == std::string_view::npos) broken();
    Arrays found;
    std::size_t entry = read<std::uint32_t>(npz, end + 16);
    for (int left = read<std::uint16_t>(npz, end + 10); left > 0; --left) {
        const auto part = [&](std::size_t at) { return static_cast<std::size_t>(read<std::uint16_t>(npz, entry + at)); };
        const bool packed = part(10) != 0;
        const std::size_t size = read<std::uint32_t>(npz, entry + 20), place = read<std::uint32_t>(npz, entry + 42);
        const std::string_view name = npz.substr(entry + 46, part(28));
        const std::size_t from = place + 30 + read<std::uint16_t>(npz, place + 26) + read<std::uint16_t>(npz, place + 28);
        const std::string_view held = npz.substr(from, size);
        found.emplace(name.substr(0, name.rfind(".npy")), array_in(packed ? unpacked(held) : std::string(held)));
        entry += 46 + part(28) + part(30) + part(32);
    }
    return found;
}

}  // namespace rail::places
