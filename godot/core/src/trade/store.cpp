#include "store.hpp"

#include <algorithm>

#include "../money/goods.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

int whole(const char* constant) { return static_cast<int>(table("station_goods", constant).integer()); }

// Lets the oldest go once there are a quarter's.
template <class T>
void push_month(std::vector<T>& months, T month) {
    months.push_back(std::move(month));
    if (static_cast<int>(months.size()) > quarter()) months.erase(months.begin());
}

template <class Key>
void add_all(Tally<Key>& to, const Tally<Key>& from, double share) {
    for (const auto& [key, amount] : from) to.add(key, amount * share);
}

Value value_of(const Moved& moved) {
    return Dict{{"unloaded", as_dict(moved.unloaded)},
                {"loaded", as_dict(moved.loaded)},
                {"at_once", as_dict(moved.at_once)},
                {"handed", as_dict(moved.handed)}};
}

void read_tally(Tally<Good>& tally, const Value& read) {
    for (const auto& [name, amount] : read.dict()) tally.add(named<Good>(name), amount.real());
}

void read_tally(Tally<TakenFor>& tally, const Value& read) {
    for (const auto& [key, amount] : read.dict()) {
        const auto bar = key.find('|');
        tally.add({named<Need>(key.substr(0, bar)), named<Good>(key.substr(bar + 1))}, amount.real());
    }
}

Moved moved_from(const Value& read) {
    Moved found;
    read_tally(found.unloaded, read["unloaded"]);
    read_tally(found.loaded, read["loaded"]);
    read_tally(found.at_once, read["at_once"]);
    read_tally(found.handed, read["handed"]);
    return found;
}

const std::vector<Good>& all_goods() {
    static const std::vector<Good> GOODS = all_of<Good>();
    return GOODS;
}

}  // namespace

int quarter() {
    static const int MONTHS = static_cast<int>(table("clock", "QUARTER").integer());
    return MONTHS;
}

int storage_cars(int upgrade) {
    static const int FIRST = whole("STORAGE_CARS"), STEP = whole("STORAGE_STEP");
    return FIRST + upgrade / STEP;
}

int station_cars(int level, int upgrades) {
    static const int EACH = whole("LEVEL_CARS");
    int found = EACH * level;
    for (int upgrade = 0; upgrade < upgrades; ++upgrade) found += storage_cars(upgrade);
    return found;
}

Dict as_dict(const Goods& goods) {
    Dict found;
    for (const Good good : all_goods())
        if (goods[good] != 0.0) found.set(name_of(good), goods[good]);
    return found;
}

Goods goods_from(const Value& read) {
    return {read, 0.0, [](const Value& one) { return one.real(); }};
}

Dict as_dict(const Tally<Good>& tally) {
    Dict found;
    for (const auto& [good, amount] : tally) found.set(name_of(good), amount);
    return found;
}

Dict as_dict(const Tally<TakenFor>& tally) {
    Dict found;
    for (const auto& [taken, amount] : tally) found.set(name_of(taken.first) + "|" + name_of(taken.second), amount);
    return found;
}

void Moved::add(const Moved& other, double share) {
    add_all(unloaded, other.unloaded, share);
    add_all(loaded, other.loaded, share);
    add_all(at_once, other.at_once, share);
    add_all(handed, other.handed, share);
}

StationStore::StationStore(const Value& read)
    : brought(goods_from(read["brought"])),
      stockpile(goods_from(read["stockpile"])),
      reserved(goods_from(read["reserved"])),
      traded(read.find("traded") != nullptr),
      moving_(moved_from(read["moving"])) {
    for (const auto& [name, parcels] : read["origins"].dict()) origins[named<Good>(name)] = parcels_from(parcels);
    for (const Value& month : read["months_got"].list()) months_got_.push_back(goods_from(month));
    for (const Value& month : read["months_moved"].list()) months_moved_.push_back(moved_from(month));
}

Value StationStore::value() const {
    Dict from;
    for (const Good good : all_goods())
        if (!origins[good].empty()) from.set(name_of(good), as_value(origins[good]));
    Dict found = {{"brought", as_dict(brought)},
                  {"stockpile", as_dict(stockpile)},
                  {"reserved", as_dict(reserved)},
                  {"origins", std::move(from)},
                  {"months_got", listed(months_got_, [](const Goods& month) { return as_dict(month); })},
                  {"moving", value_of(moving_)},
                  {"months_moved", listed(months_moved_, value_of)}};
    if (traded) found.set("traded", true);
    return found;
}

double StationStore::room(Good good) const { return std::max(0.0, limit(good) - held(good)); }

std::vector<Good> StationStore::freight() const {
    std::vector<Good> found;
    for (const Good good : all_goods())
        if (!is_traveller(good) && held(good) > 0) found.push_back(good);
    return found;
}

std::vector<Good> StationStore::waiting() const {
    std::vector<Good> found;
    for (const Good good : all_goods())
        if (is_traveller(good) && stockpile[good] != 0) found.push_back(good);
    return found;
}

std::optional<Good> StationStore::fullest() const {
    std::optional<Good> found;
    double most = 0.0;
    for (const Good good : freight()) {
        const double full = held(good) / (limit(good) > 0 ? limit(good) : 1.0);
        if (!found || full > most || (full == most && name_of(good) > name_of(*found))) {
            found = good;
            most = full;
        }
    }
    return found;
}

void StationStore::bring(Good good, const Parcels& parcels) {
    for (const auto& [origin, amount] : parcels) {
        add_parcels(origins[good], origin, amount);
        brought[good] += amount;
    }
}

void StationStore::put(Cell station, Good good, Parcels parcels) {
    const auto home = std::ranges::find(parcels, Origin(station), &std::pair<Origin, double>::first);
    if (home != parcels.end()) {
        if (home->second > 0) stockpile[good] += home->second;
        parcels.erase(home);
    }
    bring(good, parcels);
}

Parcels StationStore::release(Good good, double amount) {
    const double held = brought[good];
    amount = std::min(amount, held);
    brought[good] = held - amount;
    return take_parcels(origins[good], amount, held);
}

void StationStore::board(Good good, double amount) { stockpile[good] = std::min(limit(good), amount); }

void StationStore::count_month(Goods got) {
    push_month(months_got_, std::move(got));
    push_month(months_moved_, std::move(moving_));
    moving_ = {};
}

Moved StationStore::went(int months) const {
    const std::size_t counted = std::min(months_moved_.size(), static_cast<std::size_t>(months));
    Moved usual;
    for (std::size_t i = months_moved_.size() - counted; i < months_moved_.size(); ++i)
        usual.add(months_moved_[i], 1.0 / static_cast<double>(counted));
    return usual;
}

Goods StationStore::came(int months, int ago) const {
    const int end = std::max(0, static_cast<int>(months_got_.size()) - ago);
    const int begin = std::max(0, end - months);
    Goods total;
    for (int i = begin; i < end; ++i)
        for (const Good good : all_goods()) total[good] += months_got_[static_cast<std::size_t>(i)][good];
    if (end > begin)
        for (const Good good : all_goods()) total[good] /= end - begin;
    return total;
}

Goods StationStore::last_quarter() const {
    Goods total;
    for (const Goods& month : months_got_)
        for (const Good good : all_goods()) total[good] += month[good];
    return total;
}

}  // namespace rail
