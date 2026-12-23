#include "words.hpp"

#include <array>
#include <cctype>
#include <cmath>
#include <cstdio>

namespace rail {

namespace {

std::string printed(const char* how, double value) {
    std::array<char, 64> found;
    std::snprintf(found.data(), found.size(), how, value);
    return found.data();
}

std::string printed(const char* how, int decimals, double value) {
    std::array<char, 400> found;
    std::snprintf(found.data(), found.size(), how, decimals, value);
    return found.data();
}

const char* part_name(int denominator) {
    static constexpr std::array NAMES{"half", "third", "quarter", "fifth", "sixth", "seventh"};
    return NAMES[static_cast<std::size_t>(denominator - 2)];
}

}  // namespace

std::string with_commas(double amount, int decimals) {
    std::string digits = printed("%.*f", decimals, amount);
    const std::size_t first = digits[0] == '-' ? 1 : 0;
    const std::size_t dot = std::min(digits.find('.'), digits.size());
    for (std::size_t at = dot; at > first + 3;) digits.insert(at -= 3, ",");
    return digits;
}

std::string dollars(double amount, bool cents) {
    if (cents) return "$" + with_commas(amount, 2);
    return (amount < -0.5 ? "-$" : "$") + with_commas(std::abs(amount));
}

std::string short_dollars(double amount) {
    struct Unit {
        double least, unit;
        const char* letter;
    };
    static constexpr std::array<Unit, 3> UNITS{{{999.5e6, 1e9, "B"}, {999.5e3, 1e6, "M"}, {9'999.5, 1e3, "K"}}};
    const double size = std::abs(amount);
    for (const auto& [least, unit, letter] : UNITS)
        if (size >= least) return (amount < -0.5 ? "-$" : "$") + printed("%.3g", size / unit) + letter;
    return dollars(amount);
}

std::string tonnes_text(double tonnes) {
    std::string found = with_commas(tonnes, 1);
    if (found.ends_with(".0")) found.resize(found.size() - 2);
    return found;
}

std::string plural(std::string_view word, int n) { return std::string(word) + (n == 1 ? "" : "s"); }

std::string several(std::string_view name) {
    if (const std::size_t of = name.find(" of "); of != std::string_view::npos)
        return several(name.substr(0, of)) + std::string(name.substr(of));
    const auto ends = [&](std::string_view end) { return name.ends_with(end); };
    if (ends("s")) return std::string(name);
    if (ends("ch") || ends("sh") || ends("x")) return std::string(name) + "es";
    if (ends("y") && name.size() > 1 && std::string_view("aeou").find(name[name.size() - 2]) == std::string_view::npos)
        return std::string(name.substr(0, name.size() - 1)) + "ies";
    return std::string(name) + "s";
}

std::string capital(std::string text) {
    if (!text.empty()) text[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(text[0])));
    return text;
}

std::string times_over(std::string_view name, int n) {
    return std::string(name) + (n == 1 ? "" : " x" + std::to_string(n));
}

std::string counted(int n) {
    static constexpr std::array NUMBERS{"no",  "one",   "two",   "three", "four", "five",   "six",
                                        "seven", "eight", "nine", "ten",   "eleven", "twelve"};
    return n >= 0 && n < static_cast<int>(NUMBERS.size()) ? NUMBERS[static_cast<std::size_t>(n)] : with_commas(n);
}

std::string share_of(double share) {
    for (int denominator = 2; denominator <= 7; ++denominator) {
        const double part = std::round(share * denominator);
        if (part <= 0 || part >= denominator || std::abs(part / denominator - share) >= 1e-9) continue;
        const std::string name = part_name(denominator);
        if (denominator == 2) return name;
        return part == 1 ? "a " + name : counted(static_cast<int>(part)) + " " + name + "s";
    }
    return percent(share);
}

std::string percent(double share, int decimals) { return printed("%.*f", decimals, share * 100.0) + "%"; }

std::string times(double factor) {
    if (factor == 2.0) return "twice";
    if (factor == 3.0) return "three times";
    return printed("%g", factor) + " times";
}

std::string either(const std::vector<std::string>& items) {
    std::string found;
    for (std::size_t i = 0; i < items.size(); ++i)
        found += (i == 0 ? "" : i + 1 == items.size() ? " or " : ", ") + items[i];
    return found;
}

}  // namespace rail
