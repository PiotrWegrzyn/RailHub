#include "lots.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

#include "../tables.hpp"

namespace rail {

namespace {

constexpr std::array LAYERS = {"terrain", "vegetation", "temperature", "height_m", "relief", "stream"};
// What lies past the place's file: the sea.
constexpr std::array PAST = {static_cast<int>(Terrain::SEA), static_cast<int>(Vegetation::BARREN),
                             static_cast<int>(Temperature::NORMAL), 0, static_cast<int>(Relief::FLAT), 0};
using Layers = std::array<Ints, LAYERS.size()>;

const Value& rule(const char* constant) { return table("lots", constant); }

const double SQRT3 = std::sqrt(3.0);

Window window_from(const Value& read) {
    const auto part = [&](int at) { return static_cast<int>(read[at].integer()); };
    return {part(0), part(1), part(2), part(3)};
}

// A layer of a place's file as a number a cell: written out, or as a value and how many cells on end have it.
Ints read_layer(const std::string& file, const char* name) {
    if (const Value* whole = table(file, "layers").find(name)) return whole->ints();
    const Ints runs = table(file, "runs")[name].ints();
    Ints found;
    for (std::size_t i = 0; i + 1 < runs.size(); i += 2) found.insert(found.end(), static_cast<std::size_t>(runs[i + 1]), runs[i]);
    return found;
}

// A window of the place's map as nobody lives on it.
Layers bare(const std::string& file, Window window) {
    const Window held = window_from(table(file, "window"));
    const int left = std::max(window.left, held.left), right = std::min(window.left + window.cols, held.left + held.cols);
    const int top = std::max(window.top, held.top), bottom = std::min(window.top + window.rows, held.top + held.rows);
    Layers found;
    for (std::size_t i = 0; i < LAYERS.size(); ++i) {
        found[i].assign(static_cast<std::size_t>(window.rows * window.cols), PAST[i]);
        const Ints all = read_layer(file, LAYERS[i]);
        for (int row = top; row < bottom && left < right; ++row)
            std::copy_n(all.begin() + (row - held.top) * held.cols + left - held.left, right - left,
                        found[i].begin() + (row - window.top) * window.cols + left - window.left);
    }
    return found;
}

// Where a window of the place's map lies in the world, by where the place does.
Dict bounds_of(const Value& place, Window window, const Grid& grid) {
    static const double KM_PER_DEGREE = table("geo", "KM_PER_DEGREE_LAT").real();
    const Value* held = place.find("mid_lat");
    const double middle = held ? held->real() : (place["south"].real() + place["north"].real()) / 2;
    const double across = KM_PER_DEGREE * std::cos(middle * (std::numbers::pi / 180));
    const double km = grid.km_per_cell(), step = grid.centre({1, 0}).y - grid.centre({0, 0}).y;
    const double x = window.left * km, y = window.top * step * km;
    const double west = place["west"].real(), north = place["north"].real();
    return Dict{{"west", west + x / across},
                {"east", west + (x + window.cols * km) / across},
                {"south", north - (y + window.rows * step * km) / KM_PER_DEGREE},
                {"north", north - y / KM_PER_DEGREE},
                {"mid_lat", middle}};
}

}  // namespace

Value as_value(Lot lot) { return List{lot.q, lot.r}; }
Lot lot_from(const Value& read) { return {static_cast<int>(read[0].integer()), static_cast<int>(read[1].integer())}; }

void Lots::load(const Value& read) {
    if (!read) return;
    radius_ = read["radius"].real();
    middle_ = read["middle"].cell();
    for (const Value& one : read["owned"].list()) owned_.insert(lot_from(one));
    bought_ = static_cast<int>(read["bought"].integer());
    place_ = read["place"].text();
    const Window here = window_of(owned_);
    if (here.rows != land_.grid().rows() || here.cols != land_.grid().cols()) throw Wrong("The map is not that of its lots");
}

Value Lots::start() const {
    if (!any()) return {};
    return Dict{{"radius", radius_},
                {"middle", List{middle_.row, middle_.col}},
                {"owned", listed(owned_, [](Lot one) { return as_value(one); })},
                {"bought", bought_},
                {"place", place_}};
}

bool Lots::known() const { return has_table("places/" + place_); }

const Value* Lots::in_file(Lot lot) const {
    if (!known()) return nullptr;
    for (const Value& one : table("places/" + place_, "lots").list())
        if (lot_from(one["lot"]) == lot) return &one;
    return nullptr;
}

// The first costs the FIRST_FIBONACCI-th Fibonacci number of PRICE_UNIT dollars, each after it the next.
double Lots::price() const {
    static const auto FIRST = rule("FIRST_FIBONACCI").integer();
    static const double UNIT = rule("PRICE_UNIT").real();
    double now = 0.0, next = 1.0;
    for (auto i = FIRST + bought_; i > 0; --i) now = std::exchange(next, now + next);
    return now * UNIT;
}

bool Lots::for_sale(Lot lot) const {
    if (owned_.contains(lot) || in_file(lot) == nullptr) return false;
    return std::ranges::any_of(rule("AROUND").list(), [&](const Value& step) {
        return owned_.contains({lot.q + lot_from(step).q, lot.r + lot_from(step).r});
    });
}

const std::vector<std::pair<Lot, bool>>& Lots::shown() const {
    static const std::vector<std::pair<Lot, bool>> NONE;
    if (!known()) return NONE;
    if (shown_) return *shown_;
    std::set<Lot> found;
    for (const Lot lot : lots_in(window_of(owned_))) found.insert(lot);
    for (const Value& one : table("places/" + place_, "lots").list())
        if (const Lot lot = lot_from(one["lot"]); for_sale(lot)) found.insert(lot);
    shown_.emplace();
    for (const Lot lot : found)
        if (!owned_.contains(lot)) shown_->emplace_back(lot, for_sale(lot));
    return *shown_;
}

// ---- where lots lie

Point Lots::centre(Lot lot) const {
    const Point from = land_.grid().centre(middle_);
    return {from.x + radius_ * SQRT3 * (lot.q + lot.r / 2.0), from.y + radius_ * 1.5 * lot.r};
}

std::vector<Point> Lots::outline(Lot lot) const {
    const Point at = centre(lot);
    std::vector<Point> found;
    for (int i = 0; i < 6; ++i) {
        const double angle = (60.0 * i - 30.0) * (std::numbers::pi / 180);
        found.push_back({at.x + radius_ * std::cos(angle), at.y + radius_ * std::sin(angle)});
    }
    return found;
}

Lot Lots::lot_at(Point point) const {
    const Point from = land_.grid().centre(middle_);
    const double x = (point.x - from.x) / radius_, y = (point.y - from.y) / radius_;
    const double q = SQRT3 / 3 * x - y / 3, r = 2.0 / 3 * y, s = -q - r;
    const double near_q = std::nearbyint(q), near_r = std::nearbyint(r), near_s = std::nearbyint(s);
    const double off_q = std::abs(near_q - q), off_r = std::abs(near_r - r), off_s = std::abs(near_s - s);
    if (off_q > off_r && off_q > off_s) return {static_cast<int>(-near_r - near_s), static_cast<int>(near_r)};
    if (off_r > off_s) return {static_cast<int>(near_q), static_cast<int>(-near_q - near_s)};
    return {static_cast<int>(near_q), static_cast<int>(near_r)};
}

Window Lots::window_of(const std::set<Lot>& lots) const {
    const Grid& grid = land_.grid();
    const double first = grid.centre({0, 0}).y;
    std::vector<double> xs, ys;
    for (const Lot lot : lots)
        for (const Point& corner : outline(lot)) {
            xs.push_back(corner.x);
            ys.push_back((corner.y - first) / grid.row_step());
        }
    const auto [west, east] = std::ranges::minmax(xs);
    const auto [north, south] = std::ranges::minmax(ys);
    const int left = static_cast<int>(std::floor(west - 1)), right = static_cast<int>(std::ceil(east));
    int top = static_cast<int>(std::floor(north)) - 1;
    top -= top & 1;  // so that every hexagon keeps its neighbours
    const int bottom = static_cast<int>(std::ceil(south)) + 1;
    return {top, left, bottom - top + 1, right - left + 1};
}

std::vector<Lot> Lots::lots_in(Window window) const {
    std::vector<Lot> found;
    found.reserve(static_cast<std::size_t>(window.rows * window.cols));
    for (int row = 0; row < window.rows; ++row)
        for (int col = 0; col < window.cols; ++col)
            found.push_back(lot_at(land_.grid().centre({row + window.top, col + window.left})));
    return found;
}

Point Lots::on_map(Point point) const {
    const Window here = window_of(owned_);
    return {point.x - here.left, point.y - here.top * land_.grid().row_step()};
}

std::vector<Point> Lots::corners(Lot lot) const {
    std::vector<Point> found = outline(lot);
    for (Point& one : found) one = on_map(one);
    return found;
}

Point Lots::middle(Lot lot) const { return on_map(centre(lot)); }

Cell Lots::middle_cell(Lot lot) const {
    const Grid& grid = land_.grid();
    const Point at = centre(lot);
    const Window here = window_of(owned_);
    const int row = static_cast<int>(std::nearbyint((at.y - grid.centre({0, 0}).y) / grid.row_step()));
    const int col = static_cast<int>(std::nearbyint(at.x - 0.5 - 0.5 * (row & 1)));
    return {row - here.top, col - here.left};
}

// ---- the land there

Land Lots::laid_out(Window window, const std::set<Lot>& own, const Lot* fresh) const {
    const std::string file = "places/" + place_;
    const Grid& grid = land_.grid();
    const Window here = window_of(owned_);
    const std::vector<Lot> lots = lots_in(window);
    Layers layers = bare(file, window);
    const auto place = [&](int row, int col) { return static_cast<std::size_t>((row - window.top) * window.cols + col - window.left); };
    const Value game = land_.start();
    for (std::size_t i = 0; i < LAYERS.size(); ++i) {
        const Ints now = game["layers"][LAYERS[i]].ints();
        for (int at = 0; at < grid.count(); ++at) {
            const Cell cell = grid.cell(at);
            const std::size_t to = place(cell.row + here.top, cell.col + here.left);
            if (fresh == nullptr || lots[to] != *fresh) layers[i][to] = now[static_cast<std::size_t>(at)];
        }
    }
    if (fresh != nullptr) {
        const Window held = window_from(table(file, "window"));
        for (std::size_t i = 0; i < LAYERS.size(); ++i)
            if (const Value* changed = (*in_file(*fresh))["changed"].find(LAYERS[i])) {
                const Ints read = changed->ints();
                for (std::size_t k = 0; k + 2 < read.size(); k += 3) layers[i][place(read[k] + held.top, read[k + 1] + held.left)] = read[k + 2];
            }
    }
    Ints locked;
    for (const Lot lot : lots) locked.push_back(own.contains(lot) ? 0 : 1);
    Dict all;
    for (std::size_t i = 0; i < LAYERS.size(); ++i) all.set(LAYERS[i], std::move(layers[i]));
    const bool any_locked = std::ranges::find(locked, 1) != locked.end();
    return Land(Dict{{"name", land_.name},
                     {"grid", Dict{{"kind", grid.kind()}, {"rows", window.rows}, {"cols", window.cols}, {"km_per_cell", grid.km_per_cell()}}},
                     {"bounds", bounds_of(table(file, "bounds"), window, grid)},
                     {"layers", std::move(all)},
                     {"locked", any_locked ? Value(std::move(locked)) : Value()}});
}

Lots::Around Lots::around() const {
    std::set<Lot> seen;
    for (const auto& [lot, for_sale] : shown()) seen.insert(lot);
    std::set<Lot> all = owned_;
    all.insert(seen.begin(), seen.end());
    const Window here = window_of(owned_), window = window_of(all);
    Around found{laid_out(window, owned_), here.top - window.top, here.left - window.left, {}};
    for (const Lot lot : lots_in(window))
        found.whose.push_back(owned_.contains(lot) ? Whose::PLAYER : seen.contains(lot) ? Whose::SHOWN : Whose::NOBODY);
    return found;
}

Lots::Bought Lots::buy(Lot lot) {
    std::set<Lot> own = owned_;
    own.insert(lot);
    const Window before = window_of(owned_), now = window_of(own);
    Bought found{laid_out(now, own, &lot), before.top - now.top, before.left - now.left, {}, {}};
    const Value& told = *in_file(lot);
    const Window held = window_from(table("places/" + place_, "window"));
    for (const Value& here : told["built"].list()) {
        const Cell cell = {static_cast<int>(here[0].integer()) + held.top - now.top,
                           static_cast<int>(here[1].integer()) + held.left - now.left};
        for (const Value& kind : here[2].list()) found.buildings.push_back({cell, named<BuildingKind>(kind.text())});
    }
    for (const Value& one : told["names"].list())
        found.names.push_back({one[0].text(), one[1].real(), one[2].real(), one[3].real()});
    owned_ = std::move(own);
    ++bought_;
    shown_.reset();
    return found;
}

}  // namespace rail
