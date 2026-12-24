#include "odds.hpp"

#include <algorithm>
#include <cmath>

#include "../tables.hpp"
#include "../trade/points.hpp"

namespace rail {

namespace {

constexpr int POINTS = count_of<Points>;

double far_share() {
    static const double SHARE = table("breeding", "FAR_SHARE").real();
    return SHARE;
}

double weight_in(const Weights& weights, int row) {
    for (const auto& [one, weight] : weights)
        if (one == row) return weight;
    return 0.0;
}

}  // namespace

Odds::Odds(const Land& land, Census& census) : land_(land), census_(census) {
    const std::vector<Line>& every = lines();
    touched_.resize(static_cast<std::size_t>(point_rows()));
    bred_.resize(static_cast<std::size_t>(POINTS) + every.size());
    for (const Line& line : every) {
        const Breeding& breeding = breeding_of(line);
        Chances& rule = rules_.emplace_back();
        rule.spawn = breeding.spawn;
        rule.pull = breeding.pull;
        rule.homes = breeding.homes;
        rule.each_served = breeding.each_served;
        rule.served = breeding.homes ? static_cast<int>(Points::POPULATION) : POINTS + line.number;
        rule.drawn = way_of(breeding.drawn_near, breeding.drawn_far);
        if (!breeding.shunned_near.empty() || !breeding.shunned_far.empty())
            rule.shunned = way_of(breeding.shunned_near, breeding.shunned_far);
        rule.ground = line.ground;
        for (const Weights* weights : {&breeding.drawn_near, &breeding.drawn_far, &breeding.shunned_near, &breeding.shunned_far})
            for (const auto& [row, weight] : *weights)
                if (std::vector<int>& by = touched_[static_cast<std::size_t>(row)]; by.empty() || by.back() != line.number)
                    by.push_back(line.number);
        bred_[static_cast<std::size_t>(rule.served)].push_back(line.number);
        all_.push_back(line.number);
    }
    const auto cells = static_cast<std::size_t>(land.grid().count());
    chances_.assign(every.size(), std::vector<double>(cells, 0.0));
    served_.resize(cells);
    highest_.assign(every.size(), 0.0);
    tops_.resize(every.size());
    kept_.assign(ways_.size(), 0.0);
    kept_at_.assign(ways_.size(), 0);
}

// What is weighed near and further out as sums of the whole neighbourhood and of what is close by: the far
// weight on all of it, and what the near one is more on the cells close by.
int Odds::way_of(const Weights& near, const Weights& far) {
    std::vector<int> rows;
    for (const Weights* weights : {&near, &far})
        for (const auto& [row, weight] : *weights)
            if (std::ranges::find(rows, row) == rows.end()) rows.push_back(row);
    Way way;
    for (const int row : rows) {
        const double by_all = weight_in(far, row), by_close = weight_in(near, row) - by_all;
        if (by_all == far_share() * weight_in(near, row)) {
            way.push_back({Term::WEIGHED, row, weight_in(near, row)});
            continue;
        }
        if (by_all != 0.0) way.push_back({Term::WHOLE, row, by_all});
        if (by_close != 0.0) way.push_back({Term::CLOSE, row, by_close});
    }
    const auto known = std::ranges::find(ways_, way);
    if (known != ways_.end()) return static_cast<int>(known - ways_.begin());
    ways_.push_back(std::move(way));
    return static_cast<int>(ways_.size()) - 1;
}

double Odds::weighed(int way, int flat) const {
    double sum = 0.0;
    for (const auto& [kind, row, weight] : ways_[static_cast<std::size_t>(way)]) {
        const double whole = census_.whole(row, flat), close = census_.close(row, flat);
        sum += weight * (kind == Term::WHOLE ? whole : kind == Term::CLOSE ? close : (1 - far_share()) * close + far_share() * whole);
    }
    return sum;
}

double Odds::doublings(int way, int flat) const { return std::log2(1 + weighed(way, flat)); }

double Odds::ground_weight(int ground, int flat) const {
    const Cell cell = land_.grid().cell(flat);
    return land_.is_locked(cell) ? 0.0 : weigh(grounds()[static_cast<std::size_t>(ground)], land_, cell);
}

void Odds::begin() {
    const int cells = land_.grid().count();
    grounds_.assign(grounds().size(), {});
    for (std::size_t ground = 0; ground < grounds_.size(); ++ground) {
        Ground& one = grounds_[ground];
        one.weights.resize(static_cast<std::size_t>(cells));
        for (int flat = 0; flat < cells; ++flat) {
            const double weight = one.weights[static_cast<std::size_t>(flat)] = ground_weight(static_cast<int>(ground), flat);
            if (weight > 0) one.cells.push_back(flat);
        }
    }
    for (int flat = 0; flat < cells; ++flat) reckon(flat, all_, false);
    find_highest();
}

// Works out the chances of these lines in a cell afresh. What a line's buildings come up by is weighed by how well
// the land suits it, and what they breed by only lets it or not; both are divided by what keeps them away.
void Odds::reckon(int flat, const std::vector<int>& lines, bool raises) {
    ++now_;
    const auto known = [&](int way) {
        const auto at = static_cast<std::size_t>(way);
        if (kept_at_[at] != now_) {
            kept_at_[at] = now_;
            kept_[at] = doublings(way, flat);
        }
        return kept_[at];
    };
    const auto here = static_cast<std::size_t>(flat);
    for (const int number : lines) {
        const auto at = static_cast<std::size_t>(number);
        const Chances& rule = rules_[at];
        const double land = grounds_[static_cast<std::size_t>(rule.ground)].weights[here];
        double& chance = chances_[at][here];
        Top& top = tops_[at];
        chance = 0.0;
        if (land <= 0) {
            top.fell |= top.flat == flat;
            continue;
        }
        const double drawn = known(rule.drawn);
        const double served = rule.each_served * served_in(rule.served, flat);
        const double breeding = rule.pull * served * (rule.homes ? drawn : 1.0);
        const double kept_away = rule.shunned < 0 ? 1.0 : 1.0 + known(rule.shunned);
        chance = (rule.spawn * (1 + drawn) * land + breeding) / kept_away;
        if (chance >= top.chance) top = {chance, flat};
        else top.fell |= top.flat == flat;
        if (raises) highest_[at] = std::max(highest_[at], chance);
    }
}

void Odds::built(int flat, BuildingKind kind, int many) {
    const Census::Around near = census_.around(flat);
    const auto touch = [&](int row) {
        const std::vector<int>& lines = touched_[static_cast<std::size_t>(row)];
        if (!lines.empty())
            for (const int one : near) reckon(one, lines, many > 0);
    };
    for (const auto& [points, value] : given_by(kind)) touch(static_cast<int>(points));
    if (const auto row = row_of_line(kind)) touch(*row);
}

double Odds::coming_up(const Line& line, int flat) const {
    const Chances& rule = rules_[at(line)];
    const double kept_away = rule.shunned < 0 ? 1.0 : 1.0 + doublings(rule.shunned, flat);
    return rule.spawn * (1 + doublings(rule.drawn, flat)) * land(line, flat) / kept_away;
}

double Odds::served_in(int row, int flat) const { return weight_in(served_[static_cast<std::size_t>(flat)], row); }

// The buildings come cell by cell.
void Odds::serve(const std::vector<Served>& month) {
    std::vector<int> cells, bred;
    Weights now;
    const auto count = [&](int row, double points) {
        for (auto& [held, sum] : now)
            if (held == row) {
                sum += points;
                return;
            }
        now.emplace_back(row, points);
    };
    const auto set = [&](int flat) {
        Weights& held = served_[static_cast<std::size_t>(flat)];
        bred.clear();
        const auto breeds = [&](int row) {
            const std::vector<int>& lines = bred_[static_cast<std::size_t>(row)];
            bred.insert(bred.end(), lines.begin(), lines.end());
        };
        for (const auto& [row, points] : now)
            if (weight_in(held, row) != points) breeds(row);
        for (const auto& [row, points] : held)
            if (std::ranges::find(now, row, &std::pair<int, double>::first) == now.end()) breeds(row);
        held = now;
        if (!now.empty()) cells.push_back(flat);
        if (!bred.empty()) reckon(flat, bred, false);
        now.clear();
    };
    auto before = served_cells_.begin();
    const auto clear_up_to = [&](int flat) {
        for (; before != served_cells_.end() && *before < flat; ++before) set(*before);
        if (before != served_cells_.end() && *before == flat) ++before;
    };
    for (std::size_t i = 0; i < month.size(); ++i) {
        const auto& [flat, kind, share] = month[i];
        if (i == 0 || month[i - 1].flat != flat) clear_up_to(flat);
        if (const int standing = census_.in(flat, kind); standing > 0 && share > 0) {
            const Line* line = line_of(kind);
            bool own = true;
            for (const auto& [points, value] : given_by(kind)) {
                const double served = share * share * value * standing;
                count(static_cast<int>(points), served);
                if (own && line != nullptr && !breeding_of(*line).homes) count(POINTS + line->number, served);
                own = false;
            }
        }
        if (i + 1 == month.size() || month[i + 1].flat != flat) set(flat);
    }
    clear_up_to(land_.grid().count());
    served_cells_ = std::move(cells);
    find_highest();
}

void Odds::find_highest() {
    for (std::size_t line = 0; line < chances_.size(); ++line) {
        Top& top = tops_[line];
        if (top.fell) {
            const auto most = std::ranges::max_element(chances_[line]);
            top = {*most, static_cast<int>(most - chances_[line].begin())};
        }
        highest_[line] = top.chance;
    }
}

// Cells that opened are put in their place; those that closed stay in until they are a tenth of the rest, harmless
// with no chance to grow there.
void Odds::forests_changed(const std::vector<int>& changed) {
    std::vector<int> touched = changed;
    for (const int flat : changed)
        for (int side = 0; side < census_.sides(); ++side)
            if (const int near = census_.beside(flat)[side]; near >= 0) touched.push_back(near);
    std::ranges::sort(touched);
    touched.erase(std::ranges::unique(touched).begin(), touched.end());
    std::vector<std::vector<int>> by_ground(grounds_.size());
    for (const Line& line : lines()) by_ground[static_cast<std::size_t>(line.ground)].push_back(line.number);
    for (std::size_t ground = 0; ground < grounds_.size(); ++ground) {
        if (!grounds()[ground].follows_forests) continue;
        Ground& one = grounds_[ground];
        std::vector<int> differs, opened;
        for (const int flat : touched) {
            double& held = one.weights[static_cast<std::size_t>(flat)];
            const double weight = ground_weight(static_cast<int>(ground), flat);
            if (weight == held) continue;
            if (weight > 0 && held <= 0) opened.push_back(flat);
            held = weight;
            differs.push_back(flat);
        }
        if (differs.empty()) continue;
        std::vector<int> cells;
        std::ranges::set_union(one.cells, opened, std::back_inserter(cells));
        const auto shut = std::ranges::count_if(cells, [&](int flat) { return one.weights[static_cast<std::size_t>(flat)] <= 0; });
        if (shut > static_cast<std::ptrdiff_t>(cells.size() / 10))
            std::erase_if(cells, [&](int flat) { return one.weights[static_cast<std::size_t>(flat)] <= 0; });
        one.cells = std::move(cells);
        for (const int flat : differs) reckon(flat, by_ground[ground], true);
    }
}

void Odds::load(const Value& read) {
    for (const auto& [name, cells] : read["served"].dict()) {
        const auto points = find_named<Points>(name);
        const int row = points ? static_cast<int>(*points) : POINTS + line_of(named<BuildingKind>(name))->number;
        for (const Value& one : cells.list()) served_[static_cast<std::size_t>(land_.grid().flat(one[0].cell()))].emplace_back(row, one[1].real());
    }
    for (int flat = 0; flat < land_.grid().count(); ++flat)
        if (!served_[static_cast<std::size_t>(flat)].empty()) served_cells_.push_back(flat);
    for (const auto& [name, cells] : read["shut"].dict()) {
        std::vector<int>& listed = grounds_[static_cast<std::size_t>(line_of(named<BuildingKind>(name))->ground)].cells;
        for (const Value& one : cells.list()) listed.push_back(land_.grid().flat(one.cell()));
        std::ranges::sort(listed);
    }
    for (int flat = 0; flat < land_.grid().count(); ++flat) reckon(flat, all_, false);
    find_highest();
    for (const auto& [name, highest] : read["highest"].dict()) highest_[at(*line_of(named<BuildingKind>(name)))] = highest.real();
}

Value Odds::value() const {
    const Grid& grid = land_.grid();
    Dict served, shut, highest;
    std::vector<List> by_row(bred_.size());
    for (const int flat : served_cells_)
        for (const auto& [row, points] : served_[static_cast<std::size_t>(flat)])
            by_row[static_cast<std::size_t>(row)].push_back(List{grid.cell(flat), points});
    for (int row = 0; row < static_cast<int>(by_row.size()); ++row)
        if (List& cells = by_row[static_cast<std::size_t>(row)]; !cells.empty())
            served.set(row < POINTS ? name_of(static_cast<Points>(row)) : name_of(lines()[static_cast<std::size_t>(row - POINTS)].first()),
                       std::move(cells));
    std::vector<bool> told(grounds_.size(), false);
    for (const Line& line : lines()) {
        highest.set(name_of(line.first()), highest_[at(line)]);
        const auto ground = static_cast<std::size_t>(line.ground);
        if (told[ground]) continue;
        told[ground] = true;
        List cells;
        for (const int flat : grounds_[ground].cells)
            if (grounds_[ground].weights[static_cast<std::size_t>(flat)] <= 0) cells.push_back(grid.cell(flat));
        if (!cells.empty()) shut.set(name_of(line.first()), std::move(cells));
    }
    return Dict{{"served", std::move(served)}, {"shut", std::move(shut)}, {"highest", std::move(highest)}};
}

}  // namespace rail
