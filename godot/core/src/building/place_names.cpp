#include "place_names.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>

#include "../tables.hpp"

namespace rail {

namespace {

double radians(double degrees) { return degrees * (std::numbers::pi / 180); }

}  // namespace

void PlaceNames::load(const Value& start) {
    for (const Value& one : start["places"].list())
        places_.push_back({one[0].text(), one[1].real(), one[2].real(), one[3].real()});
    for (const Value& one : start["names"].list()) names_[one[0].cell()] = one[1].text();
    numbered_ = static_cast<int>(start["numbered"].integer());
}

void PlaceNames::save(Dict& start) const {
    start.set("places", listed(places_, [](const Place& one) {
                  return Value(List{one.name, one.lon, one.lat, one.people});
              }));
    start.set("names", listed(names_, [](const auto& one) { return Value(List{one.first, one.second}); }));
    start.set("numbered", numbered_);
}

const std::string& PlaceNames::of(Cell station) {
    const auto known = names_.find(station);
    if (known != names_.end()) return known->second;
    const auto town = town_at(station);
    std::string name = town ? *town : "Station " + std::to_string(++numbered_);
    if (town)
        for (int number = 2; taken(name); ++number) name = *town + " [" + std::to_string(number) + "]";
    return names_[station] = std::move(name);
}

bool PlaceNames::taken(const std::string& name) const {
    return std::any_of(names_.begin(), names_.end(), [&](const auto& one) { return one.second == name; });
}

void PlaceNames::moved(Cell from, Cell to) {
    if (auto kept = names_.extract(from)) names_[to] = std::move(kept.mapped());
}

std::optional<std::string> PlaceNames::town_at(Cell cell) const {
    static const double km_per_degree = table("geo", "KM_PER_DEGREE_LAT").real();
    static const Value& from = table("places", "REACH_KM");
    static const double reach_km = from.real(), per_scale = table("places", "REACH_KM_PER_SCALE").real(),
                        scale = table("places", "SCALE_PEOPLE").real(), nearest_km = table("places", "NEAREST_KM").real();
    const Point at = land_.grid().centre(cell);
    const double km = land_.grid().km_per_cell();
    const Value& bounds = land_.bounds;
    const Value* held = bounds.find("mid_lat");
    const double middle = held ? held->real() : (bounds["south"].real() + bounds["north"].real()) / 2;
    const double lon = bounds["west"].real() + at.x * km / (km_per_degree * std::cos(radians(middle)));
    const double lat = bounds["north"].real() - at.y * km / km_per_degree;
    const double squeezed = std::cos(radians(lat));
    const Place *deepest = nullptr, *closest = nullptr;
    double least_depth = 0.0, least = 0.0;
    for (const Place& one : places_) {
        const double away =
            std::hypot((one.lon - lon) * km_per_degree * squeezed, (one.lat - lat) * km_per_degree);
        const double depth = away / (reach_km + per_scale * std::sqrt(one.people / scale));
        if (deepest == nullptr || depth < least_depth) deepest = &one, least_depth = depth;
        if (closest == nullptr || away < least) closest = &one, least = away;
    }
    if (deepest != nullptr && least_depth <= 1.0) return deepest->name;
    if (closest != nullptr && least <= nearest_km) return closest->name;
    return std::nullopt;
}

}  // namespace rail
