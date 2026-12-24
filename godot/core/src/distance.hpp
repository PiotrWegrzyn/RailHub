// Distances to the last digit as Python's math.dist and math.hypot give them, for what has to choose
// between ways equally long as the Python game does.
#pragma once

#include <algorithm>
#include <cmath>

#include "grid.hpp"

namespace rail {

inline double length_of(double x, double y) {
    x = std::abs(x);
    y = std::abs(y);
    const double most = std::max(x, y);
    if (most == 0.0) return 0.0;
    int exponent = 0;
    std::frexp(most, &exponent);
    const double scale = std::ldexp(1.0, -exponent);
    double sum = 1.0, squares = 0.0, sums = 0.0;
    const auto add = [&](double a, double b) {
        const double product = a * b, lost = std::fma(a, b, -product), next = sum + product;
        sums += (sum - next) + product;
        squares += lost;
        sum = next;
    };
    add(x * scale, x * scale);
    add(y * scale, y * scale);
    double found = std::sqrt(sum - 1.0 + (squares + sums));
    add(-found, found);
    found += (sum - 1.0 + (squares + sums)) / (2.0 * found);
    return found / scale;
}

inline double distance(Point a, Point b) { return length_of(a.x - b.x, a.y - b.y); }

}  // namespace rail
