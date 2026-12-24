// Sums and rounding that come out to the last digit as Python's do, so that a game played here can be
// compared with one played there: sum() of real numbers keeps what each addition loses.
#pragma once

#include <cmath>

#include "distance.hpp"

namespace rail {

class Sum {
public:
    Sum& operator+=(double x) {
        const double t = high_ + x;
        low_ += std::fabs(high_) >= std::fabs(x) ? (high_ - t) + x : (x - t) + high_;
        high_ = t;
        return *this;
    }
    operator double() const { return low_ != 0.0 && std::isfinite(low_) ? high_ + low_ : high_; }

private:
    double high_ = 0.0;
    double low_ = 0.0;
};

template <class Range, class Of>
double sum_of(const Range& range, Of of) {
    Sum found;
    for (const auto& one : range) found += of(one);
    return found;
}

// To the nearest whole number, halves to the even one.
inline double whole(double x) { return std::nearbyint(x); }

}  // namespace rail
