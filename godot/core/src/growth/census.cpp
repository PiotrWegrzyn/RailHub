#include "census.hpp"

#include <algorithm>

#include "../tables.hpp"
#include "../trade/points.hpp"

namespace rail {

namespace {

// What a building of a kind gives the cells around it, by row.
const std::vector<std::pair<int, int>>& rows_given_by(BuildingKind kind) {
    static const auto GIVEN = [] {
        By<BuildingKind, std::vector<std::pair<int, int>>> found;
        for (const BuildingKind one : all_of<BuildingKind>()) {
            for (const auto& [points, value] : given_by(one)) found[one].emplace_back(static_cast<int>(points), value);
            if (const auto row = row_of_line(one)) found[one].emplace_back(*row, points_of(one).second);
        }
        return found;
    }();
    return GIVEN[kind];
}

}  // namespace

Census::Census(const Land& land) : grid_(land.grid()), sides_(static_cast<int>(grid_.edge_normals().size())) {
    static const int STEPS = static_cast<int>(table("growth", "NEIGHBOURHOOD_STEPS").integer());
    beside_.assign(static_cast<std::size_t>(grid_.count() * sides_), -1);
    starts_.push_back(0);
    for (int flat = 0; flat < grid_.count(); ++flat) {
        int side = 0, close = 0;
        for (const Near& near : grid_.within(grid_.cell(flat), STEPS)) {
            around_.push_back(grid_.flat(near.cell));
            if (near.away == 1) beside_[static_cast<std::size_t>(flat * sides_ + side++)] = around_.back();
            close += near.away <= 1;
        }
        closes_.push_back(starts_.back() + close);
        starts_.push_back(static_cast<int>(around_.size()));
    }
    clear();
}

void Census::clear() {
    const auto cells = static_cast<std::size_t>(grid_.count());
    counts_ = {};
    standing_ = By<BuildingKind, int>(0);
    occupied_.assign(cells, 0);
    whole_.assign(static_cast<std::size_t>(point_rows()), std::vector<int>(cells, 0));
    close_ = whole_;
}

Census::Around Census::around(int flat) const {
    const auto at = static_cast<std::size_t>(flat);
    const int* all = around_.data();
    return {all + starts_[at], all + closes_[at], all + starts_[at + 1]};
}

void Census::add(int flat, BuildingKind kind, int many) {
    std::vector<std::int16_t>& counts = counts_[kind];
    if (counts.empty()) counts.assign(static_cast<std::size_t>(grid_.count()), 0);
    counts[static_cast<std::size_t>(flat)] = static_cast<std::int16_t>(counts[static_cast<std::size_t>(flat)] + many);
    standing_[kind] += many;
    occupied_[static_cast<std::size_t>(flat)] += many;
    const Around near = around(flat);
    for (const auto& [row, value] : rows_given_by(kind)) {
        std::vector<int>& whole = whole_[static_cast<std::size_t>(row)];
        std::vector<int>& close = close_[static_cast<std::size_t>(row)];
        for (const int* one = near.first; one != near.last; ++one) {
            whole[static_cast<std::size_t>(*one)] += many * value;
            if (one < near.close_end) close[static_cast<std::size_t>(*one)] += many * value;
        }
    }
}

std::vector<int> Census::cells_with(BuildingKind kind) const {
    std::vector<int> found;
    const std::vector<std::int16_t>& counts = counts_[kind];
    for (std::size_t flat = 0; flat < counts.size(); ++flat)
        if (counts[flat] > 0) found.push_back(static_cast<int>(flat));
    return found;
}

int Census::population() const {
    int found = 0;
    for (const BuildingKind kind : all_of<BuildingKind>()) found += people_in(kind) * standing_[kind];
    return found;
}

}  // namespace rail
