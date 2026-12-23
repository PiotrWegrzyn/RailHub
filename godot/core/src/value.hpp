// A value as JSON has it, and as Godot's windows and the rules hand it to each other: nothing, true
// or false, a whole number, a real one, text, a cell of the map, a list or a dictionary that keeps
// its order. Long runs of numbers go as Ints or Floats, which Godot takes as packed arrays.
#pragma once

#include <compare>
#include <cstdint>
#include <functional>
#include <initializer_list>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <type_traits>
#include <unordered_map>
#include <utility>
#include <variant>
#include <vector>

namespace rail {

struct Cell {
    int row = 0;
    int col = 0;
    auto operator<=>(const Cell&) const = default;
};

class Value;
using List = std::vector<Value>;
using Ints = std::vector<std::int32_t>;
using Floats = std::vector<float>;

// What went wrong in words: a missing key, a value of another kind, a rule asked for nonsense.
struct Wrong : std::runtime_error {
    using std::runtime_error::runtime_error;
};

class Dict {
public:
    struct Item;
    class Iterator;

    Dict() = default;
    Dict(std::initializer_list<Item> items);

    // The value under a key; the first asks for it to be there, the second makes it.
    const Value& at(std::string_view key) const;
    Value& operator[](std::string_view key);
    const Value* find(std::string_view key) const;
    bool has(std::string_view key) const { return place(key) >= 0; }
    void set(std::string_view key, Value value);
    // Calls change(value) for each of its values, which may change them.
    template <class Change>
    void each(Change change);

    std::size_t size() const { return keys_.size(); }
    bool empty() const { return keys_.empty(); }
    Iterator begin() const;
    Iterator end() const;

private:
    std::ptrdiff_t place(std::string_view key) const;

    std::vector<std::string> keys_;
    std::vector<Value> values_;
    std::unordered_map<std::string, std::size_t> places_;
};

namespace detail {

// Something kept out of line that is copied with its owner.
template <class T>
class Box {
public:
    Box(T value) : held_(std::make_unique<T>(std::move(value))) {}
    Box(const Box& other) : held_(std::make_unique<T>(*other.held_)) {}
    Box(Box&&) noexcept = default;
    Box& operator=(const Box& other) {
        held_ = std::make_unique<T>(*other.held_);
        return *this;
    }
    Box& operator=(Box&&) noexcept = default;
    T& operator*() { return *held_; }
    const T& operator*() const { return *held_; }

private:
    std::unique_ptr<T> held_;
};

}  // namespace detail

class Value {
public:
    enum class Kind { NONE, BOOL, INT, REAL, TEXT, CELL, LIST, DICT, INTS, FLOATS };

    Value() = default;
    Value(std::nullptr_t) {}
    Value(bool value) : held_(value) {}
    template <class T>
        requires(std::is_integral_v<T> && !std::is_same_v<T, bool>)
    Value(T value) : held_(static_cast<std::int64_t>(value)) {}
    template <class T>
        requires std::is_floating_point_v<T>
    Value(T value) : held_(static_cast<double>(value)) {}
    Value(const char* text) : held_(std::string(text)) {}
    Value(std::string_view text) : held_(std::string(text)) {}
    Value(std::string text) : held_(std::move(text)) {}
    Value(Cell cell) : held_(cell) {}
    Value(List list) : held_(detail::Box<List>(std::move(list))) {}
    Value(Dict dict) : held_(detail::Box<Dict>(std::move(dict))) {}
    Value(Ints ints) : held_(detail::Box<Ints>(std::move(ints))) {}
    Value(Floats floats) : held_(detail::Box<Floats>(std::move(floats))) {}

    Kind kind() const { return static_cast<Kind>(held_.index()); }
    bool is_null() const { return kind() == Kind::NONE; }
    explicit operator bool() const { return !is_null(); }

    bool truth() const;
    std::int64_t integer() const;
    double real() const;  // "inf" and "-inf" are how JSON carries what has no end
    const std::string& text() const;
    Cell cell() const;  // a cell, or [row, col]
    const List& list() const;
    List& list();
    const Dict& dict() const;
    Dict& dict();
    Ints ints() const;  // packed, or a list of whole numbers
    Floats floats() const;

    // What lies under a key of a dictionary or in a place of a list; missing is an error.
    const Value& operator[](std::string_view key) const { return dict().at(key); }
    const Value& operator[](const char* key) const { return dict().at(key); }
    const Value& operator[](std::size_t place) const;
    const Value& operator[](int place) const { return (*this)[static_cast<std::size_t>(place)]; }
    // The same, or nullptr where the key is missing or holds nothing.
    const Value* find(std::string_view key) const;

    std::string json() const;

private:
    [[noreturn]] void wrong(const char* wanted) const;

    std::variant<std::monostate, bool, std::int64_t, double, std::string, Cell, detail::Box<List>,
                 detail::Box<Dict>, detail::Box<Ints>, detail::Box<Floats>>
        held_;
};

Value read_json(std::string_view text);

// What a dictionary is made from: its value is moved out of the list it is written in.
struct Dict::Item {
    std::string_view key;
    mutable Value value;
};

class Dict::Iterator {
public:
    Iterator(const Dict& dict, std::size_t at) : dict_(&dict), at_(at) {}
    std::pair<const std::string&, const Value&> operator*() const { return {dict_->keys_[at_], dict_->values_[at_]}; }
    Iterator& operator++() {
        ++at_;
        return *this;
    }
    bool operator!=(const Iterator& other) const { return at_ != other.at_; }

private:
    const Dict* dict_;
    std::size_t at_;
};

template <class Change>
void Dict::each(Change change) {
    for (Value& one : values_) change(one);
}

inline Dict::Iterator Dict::begin() const { return {*this, 0}; }
inline Dict::Iterator Dict::end() const { return {*this, size()}; }

// A list of something, each turned into a value.
template <class Range, class Turn>
List listed(const Range& range, Turn turn) {
    List found;
    for (const auto& one : range) found.push_back(turn(one));
    return found;
}

}  // namespace rail

template <>
struct std::hash<rail::Cell> {
    std::size_t operator()(const rail::Cell& cell) const noexcept {
        const auto both = static_cast<std::uint64_t>(static_cast<std::uint32_t>(cell.row)) << 32 |
                          static_cast<std::uint32_t>(cell.col);
        return static_cast<std::size_t>(both * 0x9E3779B97F4A7C15ull ^ both >> 29);
    }
};
