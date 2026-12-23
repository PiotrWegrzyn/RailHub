// Game time: a month every SECONDS_PER_MONTH of play, from January of the year play began and on for
// ever, at one of a few speeds or standing still.
#pragma once

#include <string>
#include <vector>

#include "value.hpp"

namespace rail {

class Clock {
public:
    explicit Clock(const Value& start);
    Value start() const;

    // How much of a month these seconds of play make at the speed it runs at.
    double months_in(double seconds) const { return paused ? 0.0 : seconds * speed / seconds_per_month; }
    // Lets seconds of play pass; returns how many months turned.
    int advance(double seconds);

    int year() const { return year_of(months); }
    int year_of(int month) const { return first_year + month / 12; }
    int month() const { return months % 12; }  // 0 is January
    int day() const;
    std::string date() const { return date_of(months); }
    std::string date_of(int month) const;

    int months = 0;  // since play began
    double seconds = 0.0;
    double seconds_per_month;
    int speed = 1;
    int first_year;
    bool paused = true;
};

const std::vector<int>& speeds();

}  // namespace rail
