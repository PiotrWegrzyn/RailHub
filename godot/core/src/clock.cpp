#include "clock.hpp"

#include <algorithm>
#include <cmath>

#include "tables.hpp"

namespace rail {

Clock::Clock(const Value& start)
    : months(static_cast<int>(start["months"].integer())),
      seconds(start["seconds"].real()),
      seconds_per_month(start["seconds_per_month"].real()),
      speed(static_cast<int>(start["speed"].integer())),
      first_year(static_cast<int>(start["first_year"].integer())),
      paused(start["paused"].truth()) {}

Value Clock::start() const {
    return Dict{{"first_year", first_year},
                {"months", months},
                {"seconds", seconds},
                {"seconds_per_month", seconds_per_month},
                {"speed", speed},
                {"paused", paused}};
}

int Clock::advance(double passed) {
    if (paused) return 0;
    seconds += passed * speed;
    const int turned = static_cast<int>(std::floor(seconds / seconds_per_month));
    seconds -= turned * seconds_per_month;
    months += turned;
    return turned;
}

int Clock::day() const {
    static constexpr int DAYS[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    const int at = year();
    const bool leap = (at % 4 == 0 && at % 100 != 0) || at % 400 == 0;
    const int days = DAYS[month()] + (leap && month() == 1 ? 1 : 0);
    return std::min(days, 1 + static_cast<int>(days * seconds / seconds_per_month));
}

std::string Clock::date_of(int at) const {
    return table("clock", "MONTH_NAMES")[at % 12].text() + " " + std::to_string(year_of(at));
}

const std::vector<int>& speeds() {
    static const std::vector<int> found = [] {
        const Ints read = table("clock", "SPEEDS").ints();
        return std::vector<int>(read.begin(), read.end());
    }();
    return found;
}

}  // namespace rail
