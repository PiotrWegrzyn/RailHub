#include "value.hpp"

#include <charconv>
#include <cmath>
#include <cstdlib>
#include <limits>

namespace rail {

namespace {
// From how many keys on a dictionary finds them by hash rather than by looking through them.
constexpr std::size_t HASHED_FROM = 32;
}  // namespace

Dict::Dict(std::initializer_list<Item> items) {
    keys_.reserve(items.size());
    values_.reserve(items.size());
    for (const Item& item : items) set(item.key, std::move(item.value));
}

std::ptrdiff_t Dict::place(std::string_view key) const {
    if (keys_.size() >= HASHED_FROM) {
        const auto found = places_.find(std::string(key));
        return found == places_.end() ? -1 : static_cast<std::ptrdiff_t>(found->second);
    }
    for (std::size_t i = 0; i < keys_.size(); ++i)
        if (keys_[i] == key) return static_cast<std::ptrdiff_t>(i);
    return -1;
}

const Value* Dict::find(std::string_view key) const {
    const auto found = place(key);
    return found < 0 ? nullptr : &values_[static_cast<std::size_t>(found)];
}

const Value& Dict::at(std::string_view key) const {
    const Value* found = find(key);
    if (found == nullptr) throw Wrong("There is no \"" + std::string(key) + "\"");
    return *found;
}

Value& Dict::operator[](std::string_view key) {
    if (const auto found = place(key); found >= 0) return values_[static_cast<std::size_t>(found)];
    keys_.emplace_back(key);
    values_.emplace_back();
    if (keys_.size() == HASHED_FROM) {
        for (std::size_t i = 0; i < keys_.size(); ++i) places_[keys_[i]] = i;
    } else if (keys_.size() > HASHED_FROM) {
        places_[keys_.back()] = keys_.size() - 1;
    }
    return values_.back();
}

void Dict::set(std::string_view key, Value value) { (*this)[key] = std::move(value); }

void Value::wrong(const char* wanted) const {
    static const char* const NAMES[] = {"nothing", "true or false", "a whole number", "a number",
                                        "text",    "a cell",        "a list",         "a dictionary",
                                        "a list of whole numbers",  "a list of numbers"};
    throw Wrong(std::string("Expected ") + wanted + ", got " + NAMES[held_.index()]);
}

bool Value::truth() const {
    if (const auto* held = std::get_if<bool>(&held_)) return *held;
    if (const auto* held = std::get_if<std::int64_t>(&held_)) return *held != 0;
    wrong("true or false");
}

std::int64_t Value::integer() const {
    if (const auto* held = std::get_if<std::int64_t>(&held_)) return *held;
    if (const auto* held = std::get_if<bool>(&held_)) return *held ? 1 : 0;
    if (const auto* held = std::get_if<double>(&held_); held != nullptr && *held == std::floor(*held))
        return static_cast<std::int64_t>(*held);
    wrong("a whole number");
}

double Value::real() const {
    if (const auto* held = std::get_if<double>(&held_)) return *held;
    if (const auto* held = std::get_if<std::int64_t>(&held_)) return static_cast<double>(*held);
    if (const auto* held = std::get_if<std::string>(&held_)) {
        if (*held == "inf") return std::numeric_limits<double>::infinity();
        if (*held == "-inf") return -std::numeric_limits<double>::infinity();
    }
    wrong("a number");
}

const std::string& Value::text() const {
    if (const auto* held = std::get_if<std::string>(&held_)) return *held;
    wrong("text");
}

Cell Value::cell() const {
    if (const auto* held = std::get_if<Cell>(&held_)) return *held;
    if (const auto* held = std::get_if<detail::Box<Ints>>(&held_); held != nullptr && (**held).size() == 2)
        return {(**held)[0], (**held)[1]};
    if (const auto* held = std::get_if<detail::Box<List>>(&held_); held != nullptr && (**held).size() == 2)
        return {static_cast<int>((**held)[0].integer()), static_cast<int>((**held)[1].integer())};
    wrong("a cell");
}

const List& Value::list() const {
    if (const auto* held = std::get_if<detail::Box<List>>(&held_)) return **held;
    wrong("a list");
}

List& Value::list() {
    if (auto* held = std::get_if<detail::Box<List>>(&held_)) return **held;
    wrong("a list");
}

const Dict& Value::dict() const {
    if (const auto* held = std::get_if<detail::Box<Dict>>(&held_)) return **held;
    wrong("a dictionary");
}

Dict& Value::dict() {
    if (auto* held = std::get_if<detail::Box<Dict>>(&held_)) return **held;
    wrong("a dictionary");
}

Ints Value::ints() const {
    if (const auto* held = std::get_if<detail::Box<Ints>>(&held_)) return **held;
    Ints found;
    for (const Value& one : list()) found.push_back(static_cast<std::int32_t>(one.integer()));
    return found;
}

Floats Value::floats() const {
    if (const auto* held = std::get_if<detail::Box<Floats>>(&held_)) return **held;
    Floats found;
    if (const auto* held = std::get_if<detail::Box<Ints>>(&held_)) {
        for (const std::int32_t one : **held) found.push_back(static_cast<float>(one));
        return found;
    }
    for (const Value& one : list()) found.push_back(static_cast<float>(one.real()));
    return found;
}

const Value& Value::operator[](std::size_t place) const {
    const List& all = list();
    if (place >= all.size())
        throw Wrong("There is no place " + std::to_string(place) + " in a list of " + std::to_string(all.size()));
    return all[place];
}

const Value* Value::find(std::string_view key) const {
    const Value* found = dict().find(key);
    return found == nullptr || found->is_null() ? nullptr : found;
}

namespace {

void write_text(std::string& out, std::string_view text) {
    static const char* const HEX = "0123456789abcdef";
    out += '"';
    for (const char one : text) {
        switch (one) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\t': out += "\\t"; break;
            case '\r': out += "\\r"; break;
            default:
                if (static_cast<unsigned char>(one) < 0x20) {
                    out += "\\u00";
                    out += HEX[one >> 4 & 15];
                    out += HEX[one & 15];
                } else {
                    out += one;
                }
        }
    }
    out += '"';
}

template <class T>
void write_number(std::string& out, T value) {
    char digits[40];
    const auto done = std::to_chars(digits, digits + sizeof digits, value);
    out.append(digits, done.ptr);
}

void write_real(std::string& out, double value) {
    if (std::isnan(value)) {
        out += "null";
    } else if (std::isinf(value)) {
        out += value > 0 ? "\"inf\"" : "\"-inf\"";
    } else {
        const std::size_t from = out.size();
        write_number(out, value);
        if (out.find_first_of(".e", from) == std::string::npos) out += ".0";
    }
}

void write(std::string& out, const Value& value) {
    switch (value.kind()) {
        case Value::Kind::NONE: out += "null"; break;
        case Value::Kind::BOOL: out += value.truth() ? "true" : "false"; break;
        case Value::Kind::INT: write_number(out, value.integer()); break;
        case Value::Kind::REAL: write_real(out, value.real()); break;
        case Value::Kind::TEXT: write_text(out, value.text()); break;
        case Value::Kind::CELL: {
            const Cell cell = value.cell();
            out += '[';
            write_number(out, cell.row);
            out += ',';
            write_number(out, cell.col);
            out += ']';
            break;
        }
        case Value::Kind::LIST: {
            out += '[';
            bool first = true;
            for (const Value& one : value.list()) {
                if (!first) out += ',';
                first = false;
                write(out, one);
            }
            out += ']';
            break;
        }
        case Value::Kind::DICT: {
            out += '{';
            bool first = true;
            for (const auto& [key, one] : value.dict()) {
                if (!first) out += ',';
                first = false;
                write_text(out, key);
                out += ':';
                write(out, one);
            }
            out += '}';
            break;
        }
        case Value::Kind::INTS: {
            out += '[';
            bool first = true;
            for (const std::int32_t one : value.ints()) {
                if (!first) out += ',';
                first = false;
                write_number(out, one);
            }
            out += ']';
            break;
        }
        case Value::Kind::FLOATS: {
            out += '[';
            bool first = true;
            for (const float one : value.floats()) {
                if (!first) out += ',';
                first = false;
                write_real(out, one);
            }
            out += ']';
            break;
        }
    }
}

class Reader {
public:
    explicit Reader(std::string_view text) : text_(text) {}

    Value read_all() {
        Value found = read();
        skip();
        if (at_ != text_.size()) wrong("something after the end");
        return found;
    }

private:
    [[noreturn]] void wrong(const std::string& what) const {
        throw Wrong("JSON at " + std::to_string(at_) + ": " + what);
    }

    void skip() {
        while (at_ < text_.size() &&
               (text_[at_] == ' ' || text_[at_] == '\n' || text_[at_] == '\t' || text_[at_] == '\r'))
            ++at_;
    }

    char peek() const { return at_ < text_.size() ? text_[at_] : '\0'; }

    void take(char wanted) {
        if (peek() != wanted) wrong(std::string("expected ") + wanted);
        ++at_;
    }

    bool word(std::string_view wanted) {
        if (text_.substr(at_, wanted.size()) != wanted) return false;
        at_ += wanted.size();
        return true;
    }

    Value read() {
        skip();
        switch (peek()) {
            case '{': return read_dict();
            case '[': return read_list();
            case '"': return Value(read_text());
            case 't':
                if (word("true")) return Value(true);
                break;
            case 'f':
                if (word("false")) return Value(false);
                break;
            case 'n':
                if (word("null")) return Value();
                break;
            default: return read_number();
        }
        wrong("unknown word");
    }

    Value read_dict() {
        Dict found;
        take('{');
        skip();
        if (peek() == '}') return ++at_, Value(std::move(found));
        while (true) {
            skip();
            const std::string key = read_text();
            skip();
            take(':');
            found.set(key, read());
            skip();
            if (peek() == '}') return ++at_, Value(std::move(found));
            take(',');
        }
    }

    // A list of whole numbers only is read packed, which layers of a map are.
    Value read_list() {
        take('[');
        skip();
        if (peek() == ']') return ++at_, Value(List());
        List found;
        Ints whole;
        bool packed = true;
        while (true) {
            Value one = read();
            if (packed && one.kind() == Value::Kind::INT && fits(one.integer())) {
                whole.push_back(static_cast<std::int32_t>(one.integer()));
            } else {
                if (packed) {
                    packed = false;
                    for (const std::int32_t before : whole) found.emplace_back(before);
                }
                found.push_back(std::move(one));
            }
            skip();
            if (peek() == ']') {
                ++at_;
                if (packed && whole.size() >= PACKED_FROM) return Value(std::move(whole));
                if (packed)
                    for (const std::int32_t before : whole) found.emplace_back(before);
                return Value(std::move(found));
            }
            take(',');
        }
    }

    static bool fits(std::int64_t value) {
        return value >= std::numeric_limits<std::int32_t>::min() && value <= std::numeric_limits<std::int32_t>::max();
    }

    Value read_number() {
        const std::size_t from = at_;
        bool whole = true;
        while (at_ < text_.size()) {
            const char one = text_[at_];
            if (one == '.' || one == 'e' || one == 'E')
                whole = false;
            else if ((one < '0' || one > '9') && one != '-' && one != '+')
                break;
            ++at_;
        }
        if (at_ == from) wrong("expected a value");
        const std::string digits(text_.substr(from, at_ - from));
        if (whole) {
            std::int64_t value = 0;
            const auto done = std::from_chars(digits.data(), digits.data() + digits.size(), value);
            if (done.ec == std::errc()) return Value(value);
        }
        return Value(std::strtod(digits.c_str(), nullptr));
    }

    unsigned read_hex() {
        unsigned value = 0;
        const std::string_view digits = text_.substr(at_, 4);
        const auto done = std::from_chars(digits.data(), digits.data() + digits.size(), value, 16);
        if (done.ec != std::errc() || digits.size() < 4) wrong("a broken \\u");
        at_ += 4;
        return value;
    }

    void add_letter(std::string& out, unsigned code) {
        if (code < 0x80) {
            out += static_cast<char>(code);
        } else if (code < 0x800) {
            out += static_cast<char>(0xC0 | code >> 6);
            out += static_cast<char>(0x80 | (code & 63));
        } else if (code < 0x10000) {
            out += static_cast<char>(0xE0 | code >> 12);
            out += static_cast<char>(0x80 | (code >> 6 & 63));
            out += static_cast<char>(0x80 | (code & 63));
        } else {
            out += static_cast<char>(0xF0 | code >> 18);
            out += static_cast<char>(0x80 | (code >> 12 & 63));
            out += static_cast<char>(0x80 | (code >> 6 & 63));
            out += static_cast<char>(0x80 | (code & 63));
        }
    }

    std::string read_text() {
        std::string found;
        take('"');
        while (true) {
            if (at_ >= text_.size()) wrong("text without an end");
            const char one = text_[at_++];
            if (one == '"') return found;
            if (one != '\\') {
                found += one;
                continue;
            }
            const char escaped = peek();
            ++at_;
            switch (escaped) {
                case 'n': found += '\n'; break;
                case 't': found += '\t'; break;
                case 'r': found += '\r'; break;
                case 'b': found += '\b'; break;
                case 'f': found += '\f'; break;
                case 'u': {
                    unsigned code = read_hex();
                    if (code >= 0xD800 && code < 0xDC00 && word("\\u")) {
                        const unsigned low = read_hex();
                        code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
                    }
                    add_letter(found, code);
                    break;
                }
                default: found += escaped;
            }
        }
    }

    // Shorter lists of whole numbers stay lists, so that code going through them needs no other way.
    static constexpr std::size_t PACKED_FROM = 64;

    std::string_view text_;
    std::size_t at_ = 0;
};

}  // namespace

std::string Value::json() const {
    std::string out;
    write(out, *this);
    return out;
}

Value read_json(std::string_view text) { return Reader(text).read_all(); }

}  // namespace rail
