// Numbers as the game's text writes them, the same way the Python game does (railroads.words).
#pragma once

#include <string>
#include <string_view>
#include <vector>

namespace rail {

std::string dollars(double amount, bool cents = false);  // $15,000, -$1,200, $3.25
std::string short_dollars(double amount);                // $165K, $3.41M, whole below ten thousand
std::string with_commas(double amount, int decimals = 0);
std::string tonnes_text(double tonnes);                // to a tenth
std::string plural(std::string_view word, int n);      // "month" for one, "months" for any other number
std::string several(std::string_view name);            // "bakeries", "churches", "blocks of flats", "glassworks"
std::string capital(std::string text);                 // with its first letter made one
std::string times_over(std::string_view name, int n);  // "farm", "farm x3"
std::string counted(int n);                            // in words up to twelve
std::string share_of(double share);                    // "half", "three quarters", or a percentage
std::string percent(double share, int decimals = 0);    // "15%"
std::string times(double factor);                      // "twice", "2.5 times"
std::string either(const std::vector<std::string>& items);  // "3, 4 or 5"

}  // namespace rail
