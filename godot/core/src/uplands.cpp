#include "uplands.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <numbers>

#include "growth/luck.hpp"

namespace rail {

namespace {

// Rasters have so many steps to a cell unit; the land's heights are smoothed over SMOOTHING of them, the floor of the valleys
// under them over VALLEY, a mountain's own peak over PEAK and hills over HILLS.
constexpr int STEPS = 4, SMOOTHING = 6, VALLEY = 24, PEAK = 1, HILLS = 3;
// How mountainous the ground is by the share of mountains round it, and by the peak of a single cell: a gain and what is
// taken off.
constexpr float MOUNTAIN_GAIN = 2.4F, MOUNTAIN_FROM = 0.15F, PEAK_GAIN = 2.2F, PEAK_FROM = 0.25F;
// How high mountains stand at least, how much more along their ridges, how high the highest hill is, and how much each metre
// of the land's own height over its valley adds.
constexpr float FLOOR = 14.3F, RIDGES = 121.6F, HILL = 21.5F, OVER_VALLEY = 0.0358F;
// Hills: the square each stands in and how far off its middle, how high, how broad and how much longer than wide they are,
// all in cell units (DOWN_* of relief.py).
constexpr float GAP = 0.95F, STRAY = 0.9F, FULL = 0.55F, SPUR = 0.75F, LOWEST = 0.72F;
// Bare rock begins so high up, or higher by up to as much again by chance, and so much further up it is all bare; the same
// for snow, which lies lower on the sides turned from the light.
constexpr float TREELINE = 21.5F, TREELINE_SPREAD = 11.4F, BARE_OVER = 18.6F;
constexpr float SNOWLINE = 68.0F, SNOWLINE_SPREAD = 18.6F, SHADED = 10.0F, SNOW_OVER = 26.0F;
// The light takes slopes to be so much less steep than they stand.
constexpr float LAID_BACK = 0.51F;
// The ground lies level so many metres round what does, the street along it too, further among hills, which are cut less
// finely, and rises from there, slowly at first, by so
// much a metre on hills and on mountains; before what is built only as much as does not hide its cell from the viewer, and
// among mountains less than that, for a valley to open there.
constexpr float HILL_BESIDE = 13.0F, ROCK_BESIDE = 7.6F, STRIP_BESIDE = 6.5F, EASES = 8.0F, HILL_RISES = 0.62F, ROCK_RISES = 1.5F, BEFORE_RISES = 0.70F, OPEN_RISES = 0.45F, NEAR_BY = 240.0F;
constexpr int LEVEL_WITHIN = 3, VALLEY_WITHIN = 5;
// How finely the ground is cut from the middle of a cell to its edge, and how finely where it is seen from further off, no
// finer than that anywhere.
constexpr int HILL_CUTS = 6, ROCK_CUTS = 12;
constexpr std::array<int, 4> CUT_COARSER = {ROCK_CUTS, 6, 3, 1};
// Heat and cold run into each other over so many steps of the rasters to either side, and what grows there over so many;
// what grows on mountains counts for so little beside the land round them.
constexpr int CLIMATE = 5, GROWTH = 2;
constexpr float ON_MOUNTAINS = 0.02F;
constexpr float APART = 2.8F;  // of the points a slope is told by

constexpr int TABLE = 1024;

// The table of chance the Python game's noise is read from, its first row and column again after its last.
const std::vector<float>& table() {
    static const std::vector<float> all = [] {
        std::vector<float> found(static_cast<std::size_t>((TABLE + 1) * (TABLE + 1)));
        Luck luck(5);
        for (int row = 0; row < TABLE; ++row)
            for (int col = 0; col < TABLE; ++col)
                found[static_cast<std::size_t>(row * (TABLE + 1) + col)] = static_cast<float>(luck.next());
        for (int k = 0; k < TABLE; ++k) {
            found[static_cast<std::size_t>(k * (TABLE + 1) + TABLE)] = found[static_cast<std::size_t>(k * (TABLE + 1))];
            found[static_cast<std::size_t>(TABLE * (TABLE + 1) + k)] = found[static_cast<std::size_t>(k)];
        }
        found.back() = found.front();
        return found;
    }();
    return all;
}

float noise(float x, float y, float size, int seed) {
    const float u = x * (1.0F / size) + (static_cast<float>(seed) * 37.1F + 500.0F);
    const float v = y * (1.0F / size) + (static_cast<float>(seed) * 11.3F + 500.0F);
    const float i = std::floor(u), j = std::floor(v);
    const float s = u - i, t = v - j;
    const float fu = s * s * (3.0F - 2.0F * s), fv = t * t * (3.0F - 2.0F * t);
    static const float* const held = table().data();
    const float* at = held + (static_cast<int>(j) & (TABLE - 1)) * (TABLE + 1) + (static_cast<int>(i) & (TABLE - 1));
    const float above = at[0] * (1.0F - fu) + at[1] * fu;
    const float below = at[TABLE + 1] * (1.0F - fu) + at[TABLE + 2] * fu;
    return above * (1.0F - fv) + below * fv;
}

// Its crests are rounded off, as the ground is cut too coarsely for sharp ones.
float ridged(float x, float y, float size, int seed) {
    const float off = 2.0F * noise(x, y, size, seed) - 1.0F, crest = 1.0F - std::sqrt(off * off + 0.0012F);
    return crest * crest;
}

float chance(int a, int b, int seed) {
    const int row = (b * 7 + seed * 131) & (TABLE - 1), column = (a * 13 + seed * 71) & (TABLE - 1);
    return table()[static_cast<std::size_t>(row * (TABLE + 1) + column)];
}

float mix(float a, float b, float t) { return a + (b - a) * t; }

float smoothstep(float low, float high, float value) {
    const float t = std::clamp((value - low) / (high - low), 0.0F, 1.0F);
    return t * t * (3.0F - 2.0F * t);
}

float ridges(float x, float y) {
    const float wx = x + 0.9F * (noise(x, y, 2.5F, 11) - 0.5F), wy = y + 0.9F * (noise(x, y, 2.5F, 12) - 0.5F);
    const float big = ridged(wx, wy, 2.6F, 1);
    return 0.55F * big + 0.28F * big * ridged(wx, wy, 1.0F, 2) + 0.12F * ridged(wx, wy, 0.42F, 3) + 0.05F * ridged(wx, wy, 0.16F, 6);
}

// How high no tree stands any more: they run up the valleys in tongues and leave the ridges bare.
float last_trees(float x, float y) {
    return std::max(21.5F + 47.2F * (noise(x, y, 1.3F, 76) - 0.5F) + 18.6F * (noise(x, y, 0.4F, 77) - 0.5F) + 10.0F * (noise(x, y, 0.1F, 78) - 0.5F), 0.07F);
}

// How high the ground may rise so far from what lies level: hardly at first, and past NEAR_BY as high as it likes, so that
// nothing further off has a say.
float rises_from(float room, float by, float beside) {
    const float off = room - beside, far = off / NEAR_BY;
    return off <= 0.0F ? 0.0F : by * off * off / (off + EASES) * (1.0F + far * far);
}

// The lower of two heights, with no edge where they meet.
float lower(float a, float b) {
    const float over = 0.25F * std::max(std::min(a, b), 1.0F), meet = std::max(over - std::fabs(a - b), 0.0F);
    return std::min(a, b) - meet * meet / (4.0F * over);
}

std::uint32_t byte(float share) { return static_cast<std::uint32_t>(std::clamp(share, 0.0F, 1.0F) * 255.0F + 0.5F); }

}  // namespace

float Uplands::Raster::read(float x, float y) const {
    const float fx = std::clamp(x - 0.5F, 0.0F, static_cast<float>(cols - 1)), fy = std::clamp(y - 0.5F, 0.0F, static_cast<float>(rows - 1));
    const int col = std::min(static_cast<int>(fx), cols - 2), row = std::min(static_cast<int>(fy), rows - 2);
    const float tx = fx - static_cast<float>(col), ty = fy - static_cast<float>(row);
    const float* here = at.data() + row * cols + col;
    return (here[0] * (1 - tx) + here[1] * tx) * (1 - ty) + (here[cols] * (1 - tx) + here[cols + 1] * tx) * ty;
}

// Two passes of an average over so many steps either side, across and down.
Uplands::Raster Uplands::smooth(Raster from, int reach) {
    const auto pass = [reach](const float* into, float* out, int count, int step) {
        const double wide = 2 * reach + 1;
        const auto held = [&](int k) { return static_cast<double>(into[std::clamp(k, 0, count - 1) * step]); };
        double sum = 0.0;
        for (int k = -reach; k <= reach; ++k) sum += held(k);
        for (int k = 0; k < count; ++k) {
            out[k * step] = static_cast<float>(sum / wide);
            sum += held(k + reach + 1) - held(k - reach);
        }
    };
    std::vector<float> other(from.at.size());
    for (int round = 0; round < 2; ++round) {
        for (int col = 0; col < from.cols; ++col) pass(from.at.data() + col, other.data() + col, from.rows, from.cols);
        for (int row = 0; row < from.rows; ++row) pass(other.data() + row * from.cols, from.at.data() + row * from.cols, from.cols, 1);
    }
    return from;
}

Uplands::Uplands(const Value& land)
    : grid_(Grid::made(land["grid"])), metres_(static_cast<float>(land["metres"].real())) {
    const auto many = static_cast<std::size_t>(grid_->count());
    const Point first = grid_->centre({0, 0});
    const Floats middles = land["first_middle"].floats();
    shift_ = {first.x - middles[0], first.y - middles[1]};
    const Floats to = land["towards"].floats(), light = land["light"].floats();
    towards_ = {to[0], to[1]};
    light_ = {light[0], light[1], light[2]};
    for (const Point& corner : grid_->corners({0, 0})) corners_.push_back({(corner.x - first.x) * metres_, (corner.y - first.y) * metres_});
    for (const Point& corner : corners_) reach_ = std::max(reach_, static_cast<float>(std::hypot(corner.x, corner.y)) + 30.0F);
    for (const Point& normal : grid_->edge_normals()) normals_.push_back({normal.x * metres_ / 2, normal.y * metres_ / 2});
    mates_ = land["edge_mates"].ints();

    const Value& layers = land["layers"];
    const Ints terrain = layers["terrain"].ints(), relief = layers["relief"].ints(), heights = layers["height_m"].ints();
    const Ints heat = layers["temperature"].ints(), plants = layers["vegetation"].ints();
    const Ints streams = layers["stream"].ints(), gone = land["gone"].ints(), afar = land["afar"].ints();
    Raster height;
    const Point size = grid_->size();
    height.rows = static_cast<int>(std::ceil(size.y * STEPS));
    height.cols = static_cast<int>(std::ceil(size.x * STEPS));
    height.at.resize(static_cast<std::size_t>(height.rows * height.cols));
    Raster rocky = height, hilly = height;
    for (int row = 0; row < height.rows; ++row)
        for (int col = 0; col < height.cols; ++col) {
            Cell cell = grid_->cell_at((col + 0.5) / STEPS, (row + 0.5) / STEPS);
            cell.row = std::clamp(cell.row, 0, grid_->rows() - 1);
            cell.col = std::clamp(cell.col, 0, grid_->cols() - 1);
            const auto i = static_cast<std::size_t>(grid_->flat(cell)), at = static_cast<std::size_t>(row * height.cols + col);
            const bool dry = terrain[i] == 0;
            height.at[at] = dry ? static_cast<float>(heights[i]) : 0.0F;
            rocky.at[at] = dry && relief[i] == 2 ? 1.0F : 0.0F;
            hilly.at[at] = dry && relief[i] == 1 ? 1.0F : 0.0F;
        }
    const Raster base = smooth(std::move(height), SMOOTHING);
    over_valley_ = smooth(base, VALLEY);
    for (std::size_t k = 0; k < base.at.size(); ++k) over_valley_.at[k] = std::max(base.at[k] - over_valley_.at[k], 0.0F) * OVER_VALLEY;
    peaks_ = smooth(rocky, PEAK);
    mountains_ = smooth(std::move(rocky), SMOOTHING);
    hills_ = smooth(std::move(hilly), HILLS);

    // every hill of the map, with room round it for how far their outlines wander
    tops_left_ = -3;
    tops_top_ = -3;
    tops_across_ = static_cast<int>(size.x / GAP) + 8;
    tops_down_ = static_cast<int>(size.y / GAP) + 8;
    const auto shifted_col = static_cast<int>(std::floor(shift_.x / GAP)), shifted_row = static_cast<int>(std::floor(shift_.y / GAP));
    tops_left_ -= shifted_col;
    tops_top_ -= shifted_row;
    for (int row = tops_top_; row < tops_top_ + tops_down_; ++row)
        for (int col = tops_left_; col < tops_left_ + tops_across_; ++col) {
            const auto one = [&](float low, float most, int seed) { return low + (most - low) * chance(col, row, seed); };
            const float broad = one(0.58F, 1.0F, 23), longer = one(1.0F, 1.8F, 29), turn = one(0.0F, std::numbers::pi_v<float>, 24);
            const float c = std::cos(turn), s = std::sin(turn), thin = longer * longer, wide = broad * broad;
            const float high = one(0.5F, 1.0F, 27) * std::min(broad / longer / FULL, 1.0F);
            tops_.push_back({(static_cast<float>(col) + one(0.5F - STRAY / 2, 0.5F + STRAY / 2, 25)) * GAP,
                             (static_cast<float>(row) + one(0.5F - STRAY / 2, 0.5F + STRAY / 2, 26)) * GAP, (c * c + thin * s * s) / wide,
                             2 * c * s * (1 - thin) / wide, (s * s + thin * c * c) / wide, high * high * high});
        }

    level_ = std::make_unique<std::atomic<std::uint8_t>[]>(many);
    streets_ = std::make_unique<std::atomic<std::int32_t>[]>(many);
    level_near_ = std::make_unique<std::atomic<std::uint16_t>[]>(many);
    valleys_near_ = std::make_unique<std::atomic<std::uint16_t>[]>(many);
    strips_near_ = std::make_unique<std::atomic<std::uint16_t>[]>(many);
    strips_ = std::make_unique<std::atomic<const Strips*>[]>(many);
    mountain_.resize(many);
    wet_.resize(many);
    warmth_.assign(heat.begin(), heat.end());
    plants_ = std::make_unique<std::atomic<std::uint8_t>[]>(many);
    for (std::size_t i = 0; i < many; ++i) plants_[i].store(static_cast<std::uint8_t>(plants[i]));
    cuts_.resize(many);
    for (std::size_t i = 0; i < many; ++i) {
        mountain_[i] = terrain[i] == 0 && relief[i] == 2;
        wet_[i] = terrain[i] != 0;
        // the ground round water and where nothing shows lies level always, and minor rivers run between the hills
        if (terrain[i] != 0 || gone[i] != 0 || (streams[i] != 0 && relief[i] != 2)) {
            level_[i].store(2);
            count(level_near_, static_cast<int>(i), LEVEL_WITHIN, 1);
        }
        const Point middle = grid_->centre(grid_->cell(static_cast<int>(i)));
        float most_rocky = 0.0F, most_hilly = 0.0F;
        const auto look = [&](double x, double y) {
            const auto sx = static_cast<float>(x * STEPS), sy = static_cast<float>(y * STEPS);
            most_rocky = std::max({most_rocky, mountains_.read(sx, sy) * MOUNTAIN_GAIN - MOUNTAIN_FROM, peaks_.read(sx, sy) * PEAK_GAIN - PEAK_FROM});
            most_hilly = std::max(most_hilly, hills_.read(sx, sy));
        };
        for (int dx = -STEPS; dx <= STEPS; ++dx)
            for (int dy = -STEPS; dy <= STEPS; ++dy) look(middle.x + 0.6 * dx / STEPS, middle.y + 0.6 * dy / STEPS);
        cuts_[i] = terrain[i] != 0 ? 0 : most_rocky > 0.0F ? (afar[i] != 0 ? HILL_CUTS : ROCK_CUTS) : most_hilly > 0.0F ? HILL_CUTS : 0;
    }
}

void Uplands::count(std::unique_ptr<std::atomic<std::uint16_t>[]>& into, int cell, int reach, int by) {
    const Cell at = grid_->cell(cell);
    for (int row = std::max(at.row - reach, 0); row <= std::min(at.row + reach, grid_->rows() - 1); ++row)
        for (int col = std::max(at.col - reach, 0); col <= std::min(at.col + reach, grid_->cols() - 1); ++col)
            into[static_cast<std::size_t>(grid_->flat({row, col}))].fetch_add(static_cast<std::uint16_t>(by), std::memory_order_relaxed);
}

void Uplands::settle(int cell, bool whole, const Floats& strips) {
    const auto i = static_cast<std::size_t>(cell);
    const std::uint8_t was = level_[i].load();
    const Strips* const lay = strips_[i].load();
    const bool level = was == 1 || lay != nullptr;
    if (was != 2) level_[i].store(whole ? 1 : 0);
    const Strips* now = nullptr;
    if (!strips.empty()) {
        auto made = std::make_unique<Strips>();
        for (std::size_t k = 0; k + 4 < strips.size(); k += 5) made->push_back({strips[k], strips[k + 1], strips[k + 2], strips[k + 3], strips[k + 4]});
        now = made.get();
        laid_.push_back(std::move(made));
    }
    strips_[i].store(now, std::memory_order_release);
    if ((lay != nullptr) != (now != nullptr)) count(strips_near_, cell, 1, now != nullptr ? 1 : -1);
    const bool stays = (was != 2 && whole) || now != nullptr;
    if (level == stays) return;
    count(level_near_, cell, LEVEL_WITHIN, stays ? 1 : -1);
    if (mountain_[i]) count(valleys_near_, cell, VALLEY_WITHIN, stays ? 1 : -1);
}

int Uplands::cuts_now(int cell) const {
    const auto i = static_cast<std::size_t>(cell);
    return cuts_[i] != 0 && strips_near_[i].load(std::memory_order_relaxed) != 0 ? ROCK_CUTS : cuts_[i];
}

void Uplands::run_streets(int cell, int along) {
    const int was = streets_[static_cast<std::size_t>(cell)].exchange(along);
    if ((was != 0) != (along != 0)) count(level_near_, cell, LEVEL_WITHIN, along != 0 ? 1 : -1);
}

// How far a place lies from a cell, nothing in it.
float Uplands::away(int cell, float x, float y) const {
    const Point middle = grid_->centre(grid_->cell(cell));
    const float px = x - static_cast<float>(middle.x - shift_.x) * metres_, py = y - static_cast<float>(middle.y - shift_.y) * metres_;
    float least = 1e12F;
    bool inside = true;
    for (std::size_t k = 0; k < corners_.size(); ++k) {
        const Point &a = corners_[k], &b = corners_[(k + 1) % corners_.size()];
        const auto ax = static_cast<float>(a.x), ay = static_cast<float>(a.y);
        const float wx = static_cast<float>(b.x) - ax, wy = static_cast<float>(b.y) - ay, ox = px - ax, oy = py - ay;
        inside = inside && wx * oy - wy * ox >= 0.0F;
        const float t = std::clamp((ox * wx + oy * wy) / (wx * wx + wy * wy), 0.0F, 1.0F);
        const float dx = ox - t * wx, dy = oy - t * wy;
        least = std::min(least, dx * dx + dy * dy);
    }
    return inside ? 0.0F : std::sqrt(least);
}

// How far a place lies from the streets along a cell.
float Uplands::by_streets(int cell, float x, float y) const {
    const int along = streets_[static_cast<std::size_t>(cell)].load(std::memory_order_relaxed);
    if (along == 0) return 1e6F;
    const Point middle = grid_->centre(grid_->cell(cell));
    const float px = x - static_cast<float>(middle.x - shift_.x) * metres_, py = y - static_cast<float>(middle.y - shift_.y) * metres_;
    const std::size_t sides = normals_.size();
    float least = 1e12F;
    for (std::size_t k = 0; k < sides; ++k) {
        const auto nx = static_cast<float>(normals_[k].x), ny = static_cast<float>(normals_[k].y);
        const float half = std::hypot(nx, ny);
        if ((along >> k & 1) != 0) {
            const float over = (px * nx + py * ny) / half - half, side = (py * nx - px * ny) / half;
            const float long_ = half * std::tan(std::numbers::pi_v<float> / static_cast<float>(sides));
            const float past = std::max(std::fabs(side) - long_, 0.0F);
            least = std::min(least, over * over + past * past);
        }
        if ((along >> (sides + k) & 1) != 0) {
            const Point& next = normals_[(k + 1) % sides];
            const auto bx = nx + static_cast<float>(next.x), by = ny + static_cast<float>(next.y);
            const float reach = static_cast<float>(std::hypot(corners_[0].x, corners_[0].y)) / std::hypot(bx, by);
            least = std::min(least, (px - bx * reach) * (px - bx * reach) + (py - by * reach) * (py - by * reach));
        }
    }
    return std::sqrt(least);
}

float Uplands::most(float x, float y, float mountains, float whole) const {
    const Cell cell = grid_->cell_at(x / metres_ + shift_.x, y / metres_ + shift_.y);
    if (!grid_->contains(cell)) return 0.0F;
    const auto i = static_cast<std::size_t>(grid_->flat(cell));
    const bool valleys = valleys_near_[i].load(std::memory_order_relaxed) != 0;
    if (level_near_[i].load(std::memory_order_relaxed) == 0 && !valleys) return -1.0F;
    const int reach = valleys ? VALLEY_WITHIN : LEVEL_WITHIN;
    const float rises = mix(HILL_RISES, ROCK_RISES, mountains), beside = mix(HILL_BESIDE, ROCK_BESIDE, mountains);
    float least = 1e6F;
    // towards who looks the ground rises less, so as not to hide what is built from them
    const auto opened = [&](float dx, float dy, bool valley) {
        const float before = (dx * static_cast<float>(towards_.x) + dy * static_cast<float>(towards_.y)) / std::max(std::hypot(dx, dy), 1.0F);
        return mix(rises, std::min(rises, valley ? OPEN_RISES : BEFORE_RISES), smoothstep(-0.2F, 0.6F, before));
    };
    for (int row = std::max(cell.row - reach, 0); row <= std::min(cell.row + reach, grid_->rows() - 1); ++row)
        for (int col = std::max(cell.col - reach, 0); col <= std::min(cell.col + reach, grid_->cols() - 1); ++col) {
            const int other = grid_->flat({row, col});
            const auto o = static_cast<std::size_t>(other);
            const bool near = std::abs(row - cell.row) <= LEVEL_WITHIN && std::abs(col - cell.col) <= LEVEL_WITHIN;
            const bool valley = mountain_[o];
            if (near) least = lower(least, rises_from(by_streets(other, x, y), rises, beside));
            if (!valley && !near) continue;
            // so far off that nothing there matters to ground no higher than this
            const Point there = grid_->centre({row, col});
            const float off = std::hypot(x - static_cast<float>(there.x - shift_.x) * metres_, y - static_cast<float>(there.y - shift_.y) * metres_) - reach_;
            if (rises_from(off, valley ? OPEN_RISES : std::min(rises, BEFORE_RISES), HILL_BESIDE) > 4.0F * whole) continue;
            if (const Strips* const run = strips(other))
                for (const Strip& one : *run) {
                    const float wx = one.to_x - one.x, wy = one.to_y - one.y, long_ = wx * wx + wy * wy;
                    const float t = long_ > 0.0F ? std::clamp(((x - one.x) * wx + (y - one.y) * wy) / long_, 0.0F, 1.0F) : 0.0F;
                    const float dx = x - one.x - t * wx, dy = y - one.y - t * wy;
                    least = lower(least, rises_from(std::hypot(dx, dy) - one.half, opened(dx, dy, valley), STRIP_BESIDE));
                }
            if (!lies_level(other)) continue;
            float by = rises;
            if (level_[o].load(std::memory_order_relaxed) == 1) {
                const Point middle = grid_->centre({row, col});
                by = opened(x - static_cast<float>(middle.x - shift_.x) * metres_, y - static_cast<float>(middle.y - shift_.y) * metres_, valley);
            }
            least = lower(least, rises_from(away(other, x, y), by, beside));
        }
    return std::max(least, 0.0F);
}

const Uplands::Hill& Uplands::hill(int column, int row) const {
    const int across = std::clamp(column - tops_left_, 0, tops_across_ - 1), down = std::clamp(row - tops_top_, 0, tops_down_ - 1);
    return tops_[static_cast<std::size_t>(down * tops_across_ + across)];
}

float Uplands::downs(float x, float y) const {
    const float wx = x + 0.55F * (noise(x, y, 1.1F, 21) - 0.5F) + 0.2F * (noise(x, y, 0.38F, 31) - 0.5F);
    const float wy = y + 0.55F * (noise(x, y, 1.1F, 22) - 0.5F) + 0.2F * (noise(x, y, 0.38F, 32) - 0.5F);
    const int column = static_cast<int>(std::floor(wx / GAP)), row = static_cast<int>(std::floor(wy / GAP));
    float total = 0.0F;
    for (int dx = -1; dx <= 1; ++dx)
        for (int dy = -1; dy <= 1; ++dy) {
            const Hill& one = hill(column + dx, row + dy);
            const float ox = wx - one.x, oy = wy - one.y;
            float near = 1.0F - (one.across * ox + one.both * oy) * ox - one.up * oy * oy;
            if (near <= 0.0F) continue;
            near *= near;
            total += one.high * near * near * near;
        }
    if (total <= 0.0F) return 0.0F;
    const float run = std::clamp((noise(x, y, 2.6F, 33) - 0.3F) * 2.5F, 0.0F, 1.0F);
    const float high = std::cbrt(total) * mix(LOWEST, 1.0F, run);
    const float spurs = noise(wx, wy, 0.36F, 28) * 2.0F - 1.0F;
    const float flank = std::clamp(high * 3.0F, 0.0F, 1.0F) * std::clamp((1.0F - high) * 2.0F, 0.0F, 1.0F);
    return high * (1.0F + SPUR * flank * (0.25F - spurs * spurs));
}

Uplands::Here Uplands::here(float x, float y) const {
    const float px = x / metres_, py = y / metres_;
    const float sx = (px + static_cast<float>(shift_.x)) * STEPS, sy = (py + static_cast<float>(shift_.y)) * STEPS;
    Here found;
    found.mountains = std::clamp(std::max(mountains_.read(sx, sy) * MOUNTAIN_GAIN - MOUNTAIN_FROM, peaks_.read(sx, sy) * PEAK_GAIN - PEAK_FROM), 0.0F, 1.0F);
    found.hills = hills_.read(sx, sy);
    if (found.mountains <= 0.0F && found.hills <= 0.0F) return found;
    found.up = std::min(found.mountains + found.hills, 1.0F) * over_valley_.read(sx, sy);
    if (found.mountains > 0.0F) found.up += std::pow(found.mountains, 1.6F) * (FLOOR + RIDGES * ridges(px, py));
    if (const float rolls = found.hills * (1.0F - found.mountains) * HILL; rolls > 0.0F) found.up += rolls * downs(px, py);
    if (float cap = most(x, y, found.mountains, found.up); cap >= 0.0F) {
        // the sides of a cutting in the rock are as uneven as the rock
        cap *= mix(1.0F, 0.42F + 0.45F * noise(px, py, 0.8F, 41) + 0.65F * ridged(px, py, 0.6F, 42) + 0.2F * ridged(px, py, 0.27F, 43), found.mountains);
        const float whole = found.up;
        found.up = std::max(lower(whole, cap), 0.0F);
        found.cut = (whole - found.up) * found.mountains;
        found.within = smoothstep(0.35F, 0.65F, peaks_.read(sx, sy));
    }
    return found;
}

float Uplands::height(float x, float y) const { return here(x, y).up; }

Floats Uplands::heights(const Floats& points) const {
    Floats found(points.size() / 2);
    for (std::size_t k = 0; k < found.size(); ++k) found[k] = height(points[2 * k], points[2 * k + 1]);
    return found;
}

float Uplands::light_of(float east, float south) const {
    const float upright = 1.0F / std::sqrt(1.0F + east * east + south * south);
    return std::clamp((-east * light_[0] - south * light_[1] + light_[2]) * upright, 0.0F, 1.0F);
}

Uplands::Slope Uplands::slope(float x, float y) const {
    const float east = (height(x + APART, y) - height(x - APART, y)) / (2 * APART), south = (height(x, y + APART) - height(x, y - APART)) / (2 * APART);
    return {east, south};
}

float Uplands::climbed(const Here& at, float x, float y) const {
    return at.mountains > 0.0F ? at.up * std::min(3.0F * at.mountains, 1.0F) / last_trees(x / metres_, y / metres_) : 0.0F;
}

Floats Uplands::lies(const Floats& points) const {
    Floats found(points.size() * 2);
    for (std::size_t k = 0; k < points.size() / 2; ++k) {
        const float x = points[2 * k], y = points[2 * k + 1];
        const Here at = here(x, y);
        float* into = found.data() + 4 * k;
        into[0] = at.up;
        into[1] = at.hills;
        const Slope lies = at.up > 0.0F ? slope(x, y) : Slope{0.0F, 0.0F};
        into[2] = light_of(LAID_BACK * lies.light, LAID_BACK * lies.steep) - light_[2];
        into[3] = climbed(at, x, y);
        // nor does any stand on bare rock
        if (at.mountains > 0.0F && (rock(at, x, y, lies) & 255) > 140) into[3] = 1.0F;
    }
    return found;
}

// How bare the ground is and how much snow lies on it, each from -1 to 1, how mountainous and how hilly it is, a byte each.
std::uint32_t Uplands::rock(const Here& at, float x, float y, Slope lies) const {
    const float east = LAID_BACK * lies.light, south = LAID_BACK * lies.steep;
    const float steep = 1.0F - 1.0F / std::sqrt(1.0F + east * east + south * south);
    float bare = -1.0F, snow = -1.0F;
    if (at.mountains > 0.0F) {
        const float px = x / metres_, py = y / metres_;
        bare = ((at.up - TREELINE - TREELINE_SPREAD * noise(px, py, 0.7F, 8)) / BARE_OVER + steep * 1.5F - 0.5F) * at.mountains -
               0.6F * (1.0F - smoothstep(0.0F, 0.35F, at.mountains));
        // what is cut into the rock is bare: the sides of it, and the floor too in the midst of mountains
        bare = mix(bare, std::max(bare, 0.5F), smoothstep(3.0F, 14.0F, at.cut) * std::max(at.within, smoothstep(0.05F, 0.16F, steep)));
        const float line = SNOWLINE + SNOWLINE_SPREAD * noise(px, py, 0.6F, 9) - SHADED * (1.0F - light_of(east, south));
        snow = std::min((at.up - line) / SNOW_OVER, 1.75F - 2.4F * steep);
    }
    return byte(0.5F + 0.5F * bare) | byte(0.5F + 0.5F * snow) << 8 | byte(at.mountains) << 16 | byte(at.hills) << 24;
}

Dict Uplands::climate() const {
    const int rows = mountains_.rows, cols = mountains_.cols;
    std::array<Raster, 4> lands;
    Raster counts;
    for (Raster* one : {&lands[0], &lands[1], &lands[2], &lands[3], &counts}) {
        one->rows = rows;
        one->cols = cols;
        one->at.assign(static_cast<std::size_t>(rows * cols), 0.0F);
    }
    for (int row = 0; row < rows; ++row)
        for (int col = 0; col < cols; ++col) {
            Cell cell = grid_->cell_at((col + 0.5) / STEPS, (row + 0.5) / STEPS);
            cell.row = std::clamp(cell.row, 0, grid_->rows() - 1);
            cell.col = std::clamp(cell.col, 0, grid_->cols() - 1);
            const auto i = static_cast<std::size_t>(grid_->flat(cell)), at = static_cast<std::size_t>(row * cols + col);
            if (wet_[i]) continue;
            const int plants = plants_[i].load(std::memory_order_relaxed);
            const float counted = mountain_[i] ? ON_MOUNTAINS : 1.0F;
            counts.at[at] = counted;
            lands[0].at[at] = warmth_[i] == 2 ? counted : 0.0F;
            lands[1].at[at] = warmth_[i] == 0 ? counted : 0.0F;
            // the slopes of mild mountains are meadows
            lands[2].at[at] = plants == 0 && !(mountain_[i] && warmth_[i] == 1) ? counted : 0.0F;
            lands[3].at[at] = plants == 2 ? counted : 0.0F;
        }
    const Raster near = smooth(counts, GROWTH), far = smooth(std::move(counts), CLIMATE);
    for (std::size_t k = 0; k < lands.size(); ++k) lands[k] = smooth(std::move(lands[k]), k < 2 ? CLIMATE : GROWTH);
    Ints told(static_cast<std::size_t>(rows * cols));
    for (std::size_t at = 0; at < told.size(); ++at) {
        std::uint32_t all = 0;
        for (std::size_t k = 0; k < lands.size(); ++k) {
            const float of = k < 2 ? far.at[at] : near.at[at];
            all |= byte(of > 1e-5F ? lands[k].at[at] / of : 0.0F) << (8 * k);
        }
        told[at] = static_cast<std::int32_t>(all);
    }
    const double step = metres_ / static_cast<double>(STEPS);
    return Dict{{"rows", rows}, {"cols", cols}, {"lands", std::move(told)}, {"from", List{-shift_.x * metres_, -shift_.y * metres_}}, {"size", List{cols * step, rows * step}}};
}

Dict Uplands::lay(const Value& asked) const {
    const Ints cells = asked["cells"].ints();
    const Floats own = asked["own"].floats(), met = asked["met"].floats(), shade = asked["shade"].floats(), before = asked["before"].floats();
    const auto lapped = static_cast<float>(asked["lapped"].real());
    const std::size_t sides = corners_.size();
    Floats verts, normals, colours, uvs;
    Ints rocks;
    std::array<Ints, 4> index;
    const auto put = [&](float x, float up, float y, Slope lies, const float* land, const float* shaded, float sun, std::uint32_t rocky) {
        const float upright = 1.0F / std::sqrt(1.0F + lies.light * lies.light + lies.steep * lies.steep);
        verts.insert(verts.end(), {x, up, y});
        normals.insert(normals.end(), {-lies.light * upright, upright, -lies.steep * upright});
        colours.insert(colours.end(), {land[0], 0.5F + 0.5F * sun, land[2], land[3]});
        uvs.insert(uvs.end(), shaded, shaded + 2);
        rocks.push_back(static_cast<std::int32_t>(rocky));
    };
    struct Spot {
        float x, y;
        Here at;
        Slope lies;
    };
    std::vector<Spot> spots;
    std::size_t many = 0;
    for (const int cell : cells) {
        const auto cuts = static_cast<std::size_t>(cuts_now(cell));
        many += sides * (cuts + 1) * (cuts + 2) / 2 + 1;
    }
    for (Floats* one : {&verts, &normals}) one->reserve(3 * many);
    uvs.reserve(2 * many);
    colours.reserve(4 * many);
    rocks.reserve(many);
    index[0].reserve(6 * many);
    for (std::size_t n = 0; n < cells.size(); ++n) {
        const int cell = cells[n];
        const Point middle = grid_->centre(grid_->cell(cell));
        const float cx = static_cast<float>(middle.x - shift_.x) * metres_, cy = static_cast<float>(middle.y - shift_.y) * metres_;
        const float *mine = &own[4 * n], *corners = &met[4 * sides * n], *shaded = &shade[2 * n], *sun = &before[(sides + 1) * n];
        const int cuts = cuts_now(cell);
        bool flat = true;
        spots.clear();
        if (cuts > 0 && !lies_level(cell)) {
            for (std::size_t k = 0; k < sides; ++k) {
                const Point &a = corners_[k], &b = corners_[(k + 1) % sides];
                for (int m = 0; m <= cuts; ++m)
                    for (int s = 0; s <= cuts - m; ++s) {
                        const float u = static_cast<float>(m) / static_cast<float>(cuts), v = static_cast<float>(s) / static_cast<float>(cuts);
                        Spot spot{static_cast<float>(a.x) * u + static_cast<float>(b.x) * v, static_cast<float>(a.y) * u + static_cast<float>(b.y) * v, {}, {}};
                        spot.at = here(cx + spot.x, cy + spot.y);
                        flat = flat && spot.at.up < 0.01F;
                        spots.push_back(spot);
                    }
            }
        }
        const auto from = static_cast<std::int32_t>(verts.size() / 3);
        if (spots.empty() || flat) {
            // among mountains the ground levelled for what is built is bare as well
            const auto floor = [&](float x, float y) { return rock(cuts > 0 ? here(x, y) : Here{}, x, y, {0.0F, 0.0F}); };
            put(cx, 0.0F, cy, {0.0F, 0.0F}, mine, shaded, sun[sides], floor(cx, cy));
            for (std::size_t k = 0; k < sides; ++k) {
                const float x = cx + static_cast<float>(corners_[k].x) * lapped, y = cy + static_cast<float>(corners_[k].y) * lapped;
                put(x, 0.0F, y, {0.0F, 0.0F}, corners + 4 * k, shaded, sun[k], floor(x, y));
                const auto here_ = static_cast<std::int32_t>(k), next = static_cast<std::int32_t>((k + 1) % sides);
                for (Ints& one : index) one.insert(one.end(), {from, from + 1 + here_, from + 1 + next});
            }
            continue;
        }
        const auto place = [cuts](int m, int s) { return m * (cuts + 1) - m * (m - 1) / 2 + s; };
        const int part = place(cuts, 0) + 1;
        for (std::size_t k = 0; k < sides; ++k) {
            Spot* these = spots.data() + static_cast<std::size_t>(part) * k;
            const float *left = corners + 4 * k, *right = corners + 4 * ((k + 1) % sides);
            const int next = mates_[static_cast<std::size_t>(cell) * sides + k];
            // where the ground beside it is cut less finely the edge follows that
            if (next >= 0 && cuts_now(next) < cuts)
                for (int m = 1; m < cuts; m += 2)
                    these[place(m, cuts - m)].at.up = (these[place(m - 1, cuts - m + 1)].at.up + these[place(m + 1, cuts - m - 1)].at.up) / 2;
            for (int m = 0; m <= cuts; ++m)
                for (int s = 0; s <= cuts - m; ++s) {
                    const Spot& spot = these[place(m, s)];
                    const float u = static_cast<float>(m) / static_cast<float>(cuts), v = static_cast<float>(s) / static_cast<float>(cuts), w = 1.0F - u - v;
                    const float x = cx + spot.x, y = cy + spot.y;
                    const Slope lies = slope(x, y);
                    const std::uint32_t rocky = rock(spot.at, x, y, lies);
                    std::array<float, 4> land{};
                    for (std::size_t c = 0; c < 4; ++c) land[c] = mine[c] * w + left[c] * u + right[c] * v;
                    // the floor of the woods ends with their trees, and what grows on the meadow keeps off bare rock
                    if (spot.at.mountains > 0.0F) land[0] *= 1.0F - smoothstep(0.7F, 1.0F, climbed(spot.at, x, y));
                    land[2] = std::clamp(0.5F + (static_cast<float>(rocky & 255) / 127.5F - 1.0F - 0.12F), 0.0F, 1.0F);
                    put(cx + spot.x * lapped, spot.at.up, cy + spot.y * lapped, lies, land.data(), shaded,
                        sun[sides] * w + sun[k] * u + sun[(k + 1) % sides] * v, rocky);
                }
            const std::int32_t first = from + part * static_cast<std::int32_t>(k);
            for (std::size_t coarse = 0; coarse < index.size(); ++coarse) {
                const int step = cuts / std::min(cuts, CUT_COARSER[coarse]);
                for (int m = 0; m < cuts; m += step)
                    for (int s = 0; s < cuts - m; s += step) {
                        const std::int32_t a = first + place(m, s), b = first + place(m + step, s), c = first + place(m, s + step);
                        if (s + step >= cuts - m) {
                            index[coarse].insert(index[coarse].end(), {a, b, c});
                            continue;
                        }
                        // two triangles, parted along the higher way across, so that no ridge is cut into teeth
                        const std::int32_t d = first + place(m + step, s + step);
                        const auto up = [&](std::int32_t corner) { return verts[3 * static_cast<std::size_t>(corner) + 1]; };
                        if (up(a) + up(d) > up(b) + up(c))
                            index[coarse].insert(index[coarse].end(), {a, b, d, a, d, c});
                        else
                            index[coarse].insert(index[coarse].end(), {a, b, c, c, b, d});
                    }
            }
        }
    }
    return Dict{{"verts", std::move(verts)},   {"normals", std::move(normals)}, {"colours", std::move(colours)},  {"uvs", std::move(uvs)},
                {"rock", std::move(rocks)},    {"index", std::move(index[0])},  {"index_1", std::move(index[1])}, {"index_2", std::move(index[2])},
                {"index_3", std::move(index[3])}};
}

}  // namespace rail
