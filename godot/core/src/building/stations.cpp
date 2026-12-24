#include "stations.hpp"

#include <algorithm>

#include "../money/prices.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

int whole(const char* from, const char* constant) { return static_cast<int>(table(from, constant).integer()); }

bool names(const Value& list, Facility facility) {
    const auto& all = list.list();
    return std::any_of(all.begin(), all.end(), [&](const Value& one) { return one.text() == name_of(facility); });
}

int held_at(const std::map<Cell, int>& kept, Cell cell, int otherwise) {
    const auto found = kept.find(cell);
    return found == kept.end() ? otherwise : found->second;
}

}  // namespace

const FacilityRules& rules_of(Facility facility) {
    static const auto all = [] {
        std::vector<FacilityRules> found;
        for (const Facility one : all_of<Facility>()) {
            const Value& uses = table("facilities", "USES")[name_of(one)];
            found.push_back({named<Good>(uses[0].text()), uses[1].real(),
                             static_cast<int>(table("facilities", "LEVEL")[name_of(one)].integer()),
                             names(table("facilities", "PLACED"), one), names(table("facilities", "BY_SHED"), one)});
        }
        return found;
    }();
    return all[static_cast<std::size_t>(facility)];
}

double facility_price(Facility facility, double market_price) {
    static const double months = table("facilities", "PRICE_MONTHS").real();
    return months * rules_of(facility).amount * market_price;
}

void Stations::load(const Value& start) {
    names_.load(start);
    for (const Value& one : start["stations"].list()) {
        const Cell cell = one["cell"].cell();
        if (one["level"].integer() > 1) levels_[cell] = static_cast<int>(one["level"].integer());
        if (one["storage"].integer() > 0) storage_[cell] = static_cast<int>(one["storage"].integer());
        for (const Value& facility : one["facilities"].list()) tucked_[cell].insert(named<Facility>(facility.text()));
    }
    for (const Cell cell : built_.stations()) names_.of(cell);
}

Value Stations::start() const {
    Dict found;
    names_.save(found);
    found.set("stations", listed(built_.stations(), [this](Cell cell) {
                  const auto tucked = tucked_.find(cell);
                  List facilities;
                  if (tucked != tucked_.end())
                      for (const Facility one : tucked->second) facilities.emplace_back(name_of(one));
                  return Value(Dict{{"cell", cell},
                                    {"level", level(cell)},
                                    {"storage", storage(cell)},
                                    {"facilities", std::move(facilities)}});
              }));
    return found;
}

int Stations::level(Cell station) const { return held_at(levels_, station, 1); }

int Stations::storage(Cell station) const { return held_at(storage_, station, 0); }

Reach Stations::reach_at(int level) {
    static const int delivery = whole("trade", "DELIVERY_RADIUS"), collection = whole("trade", "COLLECTION_RADIUS");
    return {delivery + level - 1, collection + level - 1};
}

Reach Stations::reach(Cell station) const {
    static const int most = whole("railway", "REACH_LEVEL");
    return reach_at(std::min(level(station), most));
}

int Stations::most_level() {
    static const int most = whole("railway", "MAX_LEVEL");
    return most;
}

int Stations::platforms_left(Cell station) const {
    static const int from = whole("railway", "PLATFORM_LEVEL");
    const int allowed = std::max(0, level(station) - from + 1);
    return std::max(0, allowed - static_cast<int>(built_.platforms(station).size()));
}

std::set<Facility> Stations::facilities(Cell station) const {
    std::set<Facility> found;
    for (const auto& [facility, cell] : built_.annexes(station)) found.insert(facility);
    const auto tucked = tucked_.find(station);
    if (tucked != tucked_.end()) found.insert(tucked->second.begin(), tucked->second.end());
    if (const auto shed = built_.shed_of(station))
        if (const Annex* annex = built_.shed_at(*shed); annex != nullptr && annex->sand_tower)
            found.insert(Facility::SAND_TOWER);
    return found;
}

int Stations::shed_level(Cell shed) const {
    const Annex* annex = built_.shed_at(shed);
    return annex == nullptr ? 1 : annex->level;
}

int Stations::shed_stalls(int level) {
    static const int each = whole("facilities", "SHED_STALLS");
    return each * level;
}

int Stations::most_shed_level() {
    static const int most = whole("facilities", "SHED_LEVELS");
    return most;
}

double Stations::upkeep(Cell station, int era) const { return station_upkeep(level(station), era); }

std::optional<double> Stations::raise_price(Cell station, int era) const {
    const int now = level(station);
    return now < most_level() ? std::optional(level_price(now + 1, era)) : std::nullopt;
}

std::optional<double> Stations::raise_shed_price(Cell shed) const {
    const int now = shed_level(shed);
    if (now >= most_shed_level()) return std::nullopt;
    return table("facilities", "SHED_PRICES")[now - 1].real();
}

double Stations::storage_price(Cell station, int era) const { return rail::storage_price(storage(station), era); }

void Stations::raise(Cell station) {
    levels_[station] = level(station) + 1;
    ++version_;
}

void Stations::add_storage(Cell station) {
    ++storage_[station];
    ++version_;
}

void Stations::put_in(Cell station, Facility facility) {
    tucked_[station].insert(facility);
    ++version_;
}

void Stations::take_out(Cell station, Facility facility) {
    const auto found = tucked_.find(station);
    if (found == tucked_.end()) return;
    found->second.erase(facility);
    ++version_;
}

void Stations::moved(Cell from, Cell to) {
    names_.moved(from, to);
    gone(from);
}

void Stations::gone(Cell station) {
    levels_.erase(station);
    storage_.erase(station);
    tucked_.erase(station);
    ++version_;
}

}  // namespace rail
