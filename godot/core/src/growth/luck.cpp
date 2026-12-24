// numpy's own ways of drawing (distributions.c and _generator.pyx of 2.5.4), step for step and with its numbers.
// std::fma stands where numpy's build for Apple's chips does two steps as one: a sum a hair off could draw
// something else, and everything after it too.
#include "luck.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <numeric>
#include <utility>

namespace rail {

namespace {

// How many hits, going through none, one, two…: where at most 30 are expected.
std::int64_t hits_one_by_one(Dice& dice, std::int64_t tries, double hit) {
    const auto n = static_cast<double>(tries);
    const double miss = 1.0 - hit, mean = n * hit, none = std::exp(n * std::log1p(-hit));
    const auto most = static_cast<std::int64_t>(std::min(n, std::fma(10.0, std::sqrt(std::fma(mean, miss, 1.0)), mean)));
    std::int64_t hits = 0;
    double here = none, left = dice.next();
    while (left > here) {
        if (++hits > most) {
            hits = 0;
            here = none;
            left = dice.next();
        } else {
            left -= here;
            here = static_cast<double>(tries - hits + 1) * hit * here / (static_cast<double>(hits) * miss);
        }
    }
    return hits;
}

// The same where more are expected: BTPE of Kachitvichyanukul and Schmeiser, in the letters of their paper. A
// point is drawn under a triangle, a parallelogram and two tails laid over the chances, until one lies under them.
class Btpe {
public:
    Btpe(std::int64_t tries, double hit)
        : n(static_cast<double>(tries)), p(hit), q(1.0 - hit), npq(n * p * q), peak(std::fma(n, p, p)), m(std::floor(peak)),
          p1(std::floor(std::fma(2.195, std::sqrt(npq), -(4.6 * q))) + 0.5), xm(m + 0.5), xl(xm - p1), xr(xm + p1),
          c(0.134 + 20.5 / (15.3 + m)), left(steepness((peak - xl) / std::fma(-p, xl, peak))),
          right(steepness((xr - peak) / (xr * q))), p2(p1 * (1.0 + 2.0 * c)), p3(p2 + c / left), p4(p3 + c / right) {}

    std::int64_t draw(Dice& dice) const {
        while (true) {
            const double u = dice.next() * p4;
            double v = dice.next(), y = 0.0;
            if (u <= p1) return static_cast<std::int64_t>(std::floor(std::fma(-v, p1, xm) + u));
            if (u <= p2) {
                const double x = xl + (u - p1) / c;
                v = std::fma(v, c, 1.0) - std::fabs(m - x + 0.5) / p1;
                if (v > 1.0) continue;
                y = std::floor(x);
            } else if (u <= p3) {
                y = std::floor(xl + std::log(v) / left);
                if (y < 0.0 || v == 0.0) continue;
                v = v * (u - p2) * left;
            } else {
                y = std::floor(xr - std::log(v) / right);
                if (y > n || v == 0.0) continue;
                v = v * (u - p3) * right;
            }
            if (is_under(y, v)) return static_cast<std::int64_t>(y);
        }
    }

private:
    static double steepness(double a) { return a * (1.0 + a / 2.0); }

    // Whether v is no more than the chance of y hits, that of m being one.
    bool is_under(double y, double v) const {
        const double k = std::fabs(y - m);
        if (k <= 20.0 || k >= npq / 2.0 - 1.0) {
            const double s = p / q, a = s * (n + 1.0);
            double chance = 1.0;
            for (double i = m + 1.0; i <= y; ++i) chance *= a / i - s;
            for (double i = y + 1.0; i <= m; ++i) chance /= a / i - s;
            return v <= chance;
        }
        const double rho = k / npq * (std::fma(k, k / 3.0 + 0.625, 0.16666666666666666) / npq + 0.5);
        const double t = -k * k / (2.0 * npq), height = std::log(v);
        if (height < t - rho) return true;
        if (height > t + rho) return false;
        const double x1 = y + 1.0, f1 = m + 1.0, z = n + 1.0 - m, w = n - y + 1.0;
        const auto rest = [](double x) {
            const double xx = x * x;
            return (13860.0 - (462.0 - (132.0 - (99.0 - 140.0 / xx) / xx) / xx) / xx) / x / 166320.0;
        };
        const double most = std::fma(xm, std::log(f1 / x1), (n - m + 0.5) * std::log(z / w));
        return height <= std::fma(y - m, std::log(w * p / (x1 * q)), most) + rest(f1) + rest(z) - rest(x1) - rest(w);
    }

    double n, p, q, npq, peak, m, p1, xm, xl, xr, c, left, right, p2, p3, p4;
};

// The logarithm of the gamma function.
double log_gamma(double x) {
    static constexpr std::array SERIES = {8.333333333333333e-02,  -2.777777777777778e-03, 7.936507936507937e-04, -5.952380952380952e-04,
                                          8.417508417508418e-04,  -1.917526917526918e-03, 6.410256410256410e-03, -2.955065359477124e-02,
                                          1.796443723688307e-01,  -1.39243221690590e+00};
    static constexpr double LOG_TWO_PI = 1.8378770664093453;
    if (x == 1.0 || x == 2.0) return 0.0;
    const double up = x < 7.0 ? std::floor(7.0 - x) : 0.0;
    double high = x + up;
    const double small = 1.0 / high * (1.0 / high);
    double sum = SERIES.back();
    for (std::size_t i = SERIES.size() - 1; i-- > 0;) sum = sum * small + SERIES[i];
    sum = std::fma(high - 0.5, std::log(high), sum / high + 0.5 * LOG_TWO_PI) - high;
    for (int i = 0; i < static_cast<int>(up); ++i) {
        high -= 1.0;
        sum -= std::log(high);
    }
    return sum;
}

// Hörmann's PTRS, in the letters of his paper: where at least ten are expected.
std::int64_t many_expected(Dice& dice, double mean) {
    const double log_mean = std::log(mean);
    const double b = std::fma(2.53, std::sqrt(mean), 0.931), a = std::fma(0.02483, b, -0.059);
    const double inverse_alpha = 1.1239 + 1.1328 / (b - 3.4), v_r = 0.9277 - 3.6224 / (b - 2.0);
    while (true) {
        const double u = dice.next() - 0.5, v = dice.next(), us = 0.5 - std::fabs(u);
        const double k = std::floor(std::fma(2.0 * a / us + b, u, mean) + 0.43);
        if (us >= 0.07 && v <= v_r) return static_cast<std::int64_t>(k);
        if (k < 0.0 || (us < 0.013 && v > us)) continue;
        if (std::log(v) + std::log(inverse_alpha) - std::log(a / (us * us) + b) <= std::fma(k, log_mean, -mean) - log_gamma(k + 1.0))
            return static_cast<std::int64_t>(k);
    }
}

std::vector<int> counted(int count) {
    std::vector<int> found(static_cast<std::size_t>(count));
    std::iota(found.begin(), found.end(), 0);
    return found;
}

// Shuffles a list from its end down to a place in it.
void shuffle(Dice& dice, std::vector<int>& list, std::size_t down_to) {
    for (std::size_t at = list.size(); at-- > down_to;) std::swap(list[at], list[dice.below(static_cast<std::uint32_t>(at + 1))]);
}

std::vector<double> running_sums(const std::vector<double>& chances) {
    std::vector<double> sums(chances.size());
    std::partial_sum(chances.begin(), chances.end(), sums.begin());
    const double all = sums.back();
    for (double& one : sums) one /= all;
    return sums;
}

std::size_t place_of(double drawn, const std::vector<double>& sums) {
    return static_cast<std::size_t>(std::ranges::upper_bound(sums, drawn) - sums.begin());
}

}  // namespace

Luck::Luck(std::uint32_t seed) : Dice(std::span<const std::uint32_t>(&seed, 1)) {}

Luck::Luck(const Value& state) {
    const auto read = [](const Value& parts) {
        Wide whole = 0;
        for (const Value& part : parts.list()) whole = whole << 32 | static_cast<std::uint32_t>(part.integer());
        return whole;
    };
    state_ = read(state["state"]);
    step_ = read(state["step"]);
    if (const Value* left = state.find("left")) left_ = static_cast<std::uint32_t>(left->integer());
}

Value Luck::value() const {
    const auto parts = [](Wide whole) {
        List found;
        for (int by = 96; by >= 0; by -= 32) found.push_back(static_cast<std::uint32_t>(whole >> by));
        return found;
    };
    return Dict{{"state", parts(state_)}, {"step", parts(step_)}, {"left", left_ ? Value(*left_) : Value()}};
}

float Luck::next_float() { return static_cast<float>(half() >> 8) * 0x1p-24f; }

int Luck::binomial(std::int64_t tries, double chance) {
    if (tries == 0 || chance == 0.0) return 0;
    const bool rare = chance <= 0.5;
    const double rarer = rare ? chance : 1.0 - chance;
    const std::int64_t drawn = rarer * static_cast<double>(tries) <= 30.0 ? hits_one_by_one(*this, tries, rarer) : Btpe(tries, rarer).draw(*this);
    return static_cast<int>(rare ? drawn : tries - drawn);
}

std::int64_t Luck::poisson(double mean) {
    if (mean >= 10.0) return many_expected(*this, mean);
    if (mean == 0.0) return 0;
    const double least = std::exp(-mean);
    std::int64_t found = 0;
    for (double left = next(); left > least; left *= next()) ++found;
    return found;
}

std::vector<int> Luck::permutation(int count) {
    std::vector<int> found = counted(count);
    for (std::size_t last = found.size(); last-- > 1;) {
        const std::size_t mask = std::bit_ceil(last + 1) - 1;
        std::size_t at = half() & mask;
        while (at > last) at = half() & mask;
        std::swap(found[at], found[last]);
    }
    return found;
}

std::vector<int> Luck::some_of(int count, int many) {
    if (many > count) throw Wrong("more are to be drawn than there are");
    if (count > 10000 && many > count / 50) {
        std::vector<int> all = counted(count);
        shuffle(*this, all, static_cast<std::size_t>(std::max(count - many, 1)));
        return {all.end() - many, all.end()};
    }
    std::vector<int> found;
    std::vector<bool> taken(static_cast<std::size_t>(count));
    for (int last = count - many; last < count; ++last) {
        const auto one = static_cast<int>(below(static_cast<std::uint32_t>(last) + 1));
        found.push_back(taken[static_cast<std::size_t>(one)] ? last : one);
        taken[static_cast<std::size_t>(found.back())] = true;
    }
    shuffle(*this, found, 1);
    return found;
}

std::vector<int> Luck::some_of(const std::vector<double>& chances, int many) {
    if (std::ranges::count_if(chances, [](double one) { return one > 0.0; }) < many) throw Wrong("more are to be drawn than there are");
    std::vector<double> left = chances;
    std::vector<int> found;
    while (static_cast<int>(found.size()) < many) {
        const std::vector<double> sums = running_sums(left);
        for (int missing = many - static_cast<int>(found.size()); missing > 0; --missing) {
            const std::size_t one = place_of(next(), sums);
            if (std::exchange(left[one], 0.0) > 0.0) found.push_back(static_cast<int>(one));
        }
    }
    return found;
}

int Luck::one_of(const std::vector<double>& chances) { return static_cast<int>(place_of(next(), running_sums(chances))); }

}  // namespace rail
