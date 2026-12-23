// Sums, distances and rounding that come out to the last digit as Python's do, so that a game played
// here can be compared with one played there: sum() of real numbers keeps what each addition loses,
// and math.dist and math.hypot of two numbers correct their square root.
#pragma once

#include <cmath>

#include "grid.hpp"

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

inline double hypot_of(double x, double y) {
    x = std::fabs(x);
    y = std::fabs(y);
    const double most = x > y ? x : y;
    if (std::isinf(x) || std::isinf(y)) return INFINITY;
    if (std::isnan(x) || std::isnan(y)) return NAN;
    if (most == 0.0) return 0.0;
    int exponent = 0;
    std::frexp(most, &exponent);
    const double scale = std::ldexp(1.0, -exponent);
    double sum = 1.0, lost_squaring = 0.0, lost_adding = 0.0;
    const auto add = [&](double a, double b) {
        const double high = a * b, low = std::fma(a, b, -high);
        const double total = sum + high;
        lost_adding += (sum - total) + high;
        lost_squaring += low;
        sum = total;
    };
    x *= scale;
    y *= scale;
    add(x, x);
    add(y, y);
    double root = std::sqrt(sum - 1.0 + (lost_squaring + lost_adding));
    add(-root, root);
    root += (sum - 1.0 + (lost_squaring + lost_adding)) / (2.0 * root);
    return root / scale;
}

inline double distance(Point a, Point b) { return hypot_of(a.x - b.x, a.y - b.y); }

// To the nearest whole number, halves to the even one.
inline double whole(double x) { return std::nearbyint(x); }

}  // namespace rail
