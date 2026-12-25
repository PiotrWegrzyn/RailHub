#include "lots.hpp"

#include <algorithm>
#include <cmath>

#include "../places/lot_plan.hpp"
#include "../places/place_map.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

const Value& rule(const char* constant) { return table("lots", constant); }

// Lays the cells of one land over another that begins so many rows and columns above and to the left of it, those the
// other lets it.
template <class Lets>
void lay(const Land& from, Land& onto, int rows, int cols, Lets lets) {
    const Grid& grid = from.grid();
    for (int flat = 0; flat < grid.count(); ++flat) {
        const Cell cell = grid.cell(flat), there = {cell.row + rows, cell.col + cols};
        if (!lets(there)) continue;
        const auto at = static_cast<std::size_t>(flat), to = static_cast<std::size_t>(onto.grid().flat(there));
        onto.terrain[to] = from.terrain[at];
        onto.vegetation[to] = from.vegetation[at];
        onto.temperature[to] = from.temperature[at];
        onto.relief[to] = from.relief[at];
        onto.stream[to] = from.stream[at];
        onto.height_m[to] = from.height_m[at];
    }
}

}  // namespace

Value as_value(Lot lot) { return List{lot.q, lot.r}; }
Lot lot_from(const Value& read) { return {static_cast<int>(read[0].integer()), static_cast<int>(read[1].integer())}; }

void Lots::load(const Value& read) {
    if (!read) return;
    plan_ = std::make_shared<places::LotPlan>(read["radius"].real(), read["middle"].cell(), land_.shared_grid());
    for (const Value& one : read["owned"].list()) owned_.insert(lot_from(one));
    bought_ = static_cast<int>(read["bought"].integer());
    map_ = read["map"].text();
    seed_ = read["seed"].integer();
    const Window here = plan_->window_of(owned_);
    if (here.rows != land_.grid().rows() || here.cols != land_.grid().cols()) throw Wrong("The map is not that of its lots");
}

Value Lots::start() const {
    if (!any()) return {};
    return Dict{{"radius", plan_->radius()},
                {"middle", List{plan_->middle().row, plan_->middle().col}},
                {"owned", listed(owned_, [](Lot one) { return as_value(one); })},
                {"bought", bought_},
                {"map", map_},
                {"seed", seed_}};
}

const places::PlaceMap& Lots::place() const {
    if (!place_) place_ = places::place_map(map_, seed_, std::string(land_.grid().kind()));
    return *place_;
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
    return std::ranges::any_of(shown(), [&](const auto& one) { return one.first == lot && one.second; });
}

const std::vector<std::pair<Lot, bool>>& Lots::shown() const {
    if (shown_) return *shown_;
    shown_.emplace();
    if (!any()) return *shown_;
    const std::vector<Lot> offers = plan_->offers(owned_, place());
    std::set<Lot> found(offers.begin(), offers.end());
    for (const Lot lot : plan_->lots_in(plan_->window_of(owned_))) found.insert(lot);
    for (const Lot lot : found)
        if (!owned_.contains(lot)) shown_->emplace_back(lot, std::ranges::find(offers, lot) != offers.end());
    return *shown_;
}

Point Lots::on_map(Point point) const {
    const Window here = plan_->window_of(owned_);
    return {point.x - here.left, point.y - here.top * land_.grid().row_step()};
}

std::vector<Point> Lots::corners(Lot lot) const {
    std::vector<Point> found = plan_->corners(lot);
    for (Point& one : found) one = on_map(one);
    return found;
}

Point Lots::middle(Lot lot) const { return on_map(plan_->centre(lot)); }

Cell Lots::middle_cell(Lot lot) const {
    const Grid& grid = land_.grid();
    const Point at = plan_->centre(lot);
    const Window here = plan_->window_of(owned_);
    const int row = static_cast<int>(std::nearbyint((at.y - grid.centre({0, 0}).y) / grid.row_step()));
    const int col = static_cast<int>(std::nearbyint(at.x - 0.5 - 0.5 * (row & 1)));
    return {row - here.top, col - here.left};
}

Land Lots::laid_out(Window window, const std::set<Lot>& own) const {
    const Window here = plan_->window_of(owned_);
    Land found = place().window(window);
    lay(land_, found, here.top - window.top, here.left - window.left, [](Cell) { return true; });
    found.name = land_.name;
    for (const Lot lot : plan_->lots_in(window)) found.locked.push_back(!own.contains(lot));
    if (std::ranges::find(found.locked, 1) == found.locked.end()) found.locked.clear();
    return found;
}

Lots::Around Lots::around() const {
    std::set<Lot> seen, all = owned_;
    for (const auto& [lot, for_sale] : shown()) seen.insert(lot);
    all.insert(seen.begin(), seen.end());
    const Window here = plan_->window_of(owned_), window = plan_->window_of(all);
    Around found{laid_out(window, owned_), here.top - window.top, here.left - window.left, {}};
    for (const Lot lot : plan_->lots_in(window))
        found.whose.push_back(owned_.contains(lot) ? Whose::PLAYER : seen.contains(lot) ? Whose::SHOWN : Whose::NOBODY);
    return found;
}

Land Lots::bare(Lot lot) const { return plan_->land_of({lot}, place()); }

Lots::Bought Lots::buy(Lot lot, const Land& grown) {
    std::set<Lot> own = owned_;
    own.insert(lot);
    const Window before = plan_->window_of(owned_), alone = plan_->window_of({lot}), now = plan_->window_of(own);
    Bought found{laid_out(now, own), before.top - now.top, before.left - now.left, alone.top - now.top, alone.left - now.left, {}};
    const std::vector<Lot> lots = plan_->lots_in(now);
    for (std::size_t at = 0; at < lots.size(); ++at)
        if (lots[at] == lot) found.cells.insert(found.land.grid().cell(static_cast<int>(at)));
    lay(grown, found.land, found.lot_rows, found.lot_cols, [&](Cell cell) { return found.cells.contains(cell); });
    owned_ = std::move(own);
    ++bought_;
    shown_.reset();
    return found;
}

}  // namespace rail
