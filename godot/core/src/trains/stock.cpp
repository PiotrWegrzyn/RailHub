#include "stock.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <map>

#include "../sums.hpp"
#include "../tables.hpp"
#include "../words.hpp"

namespace rail {

namespace {

const Value& kept(const char* constant) { return table("trains", constant); }
double number(const char* constant) { return kept(constant).real(); }
int count(const char* constant) { return static_cast<int>(kept(constant).integer()); }

constexpr std::size_t GOODS = static_cast<std::size_t>(count_of<Good>);
std::size_t at(Good good) { return static_cast<std::size_t>(good); }

// A number for each good: its own in the table, or the same for all the others.
std::array<double, GOODS> by_good(const Value& given, double otherwise) {
    std::array<double, GOODS> found;
    found.fill(otherwise);
    for (const auto& [name, amount] : given.dict()) found[at(named<Good>(name))] = amount.real();
    return found;
}

std::vector<double> reals(const char* constant) {
    std::vector<double> found;
    for (const Value& one : kept(constant).list()) found.push_back(one.real());
    return found;
}

// A car size so many sizes up CAR_SIZES, or down.
double bigger(double size, int levels) {
    static const std::vector<double> sizes = reals("CAR_SIZES");
    const int found = static_cast<int>(std::find(sizes.begin(), sizes.end(), size) - sizes.begin());
    return sizes[static_cast<std::size_t>(std::clamp(found + levels, 0, static_cast<int>(sizes.size()) - 1))];
}

const Dict& named_in(const char* constant) { return kept(constant).dict(); }

std::string counted_as(double amount) {
    char text[64];
    std::snprintf(text, sizeof text, "%.0f", amount);
    return text;
}

}  // namespace

void add_parcels(Parcels& parcels, Origin origin, double amount) {
    for (auto& [from, held] : parcels) {
        if (from == origin) {
            held += amount;
            return;
        }
    }
    parcels.emplace_back(origin, amount);
}

Parcels take_parcels(Parcels& parcels, double amount, double total) {
    if (total <= 0 || amount <= 0) return {};
    const double share = std::min(1.0, amount / total);
    Parcels taken;
    Sum known;
    for (auto& [origin, held] : parcels) {
        if (held <= 0) continue;
        const double part = held * share;
        taken.emplace_back(origin, part);
        known += part;
        held -= part;
    }
    const double unknown = amount - known;
    if (unknown > 1e-9) add_parcels(taken, std::nullopt, unknown);
    return taken;
}

Value as_value(const Parcels& parcels) {
    return listed(parcels, [](const auto& one) {
        return List{one.first ? Value(*one.first) : Value(), one.second};
    });
}

Parcels parcels_from(const Value& read) {
    Parcels found;
    for (const Value& one : read.list())
        found.emplace_back(one[0].is_null() ? Origin() : Origin(one[0].cell()), one[1].real());
    return found;
}

bool Cargo::takes(Good good) const { return std::find(goods.begin(), goods.end(), good) != goods.end(); }

Cargo Cargo::with(Good good) const {
    Cargo found = *this;
    if (!takes(good)) found.goods.push_back(good);
    return found;
}

Cargo Cargo::without(Good good) const {
    Cargo found = *this;
    std::erase(found.goods, good);
    return found;
}

std::string Cargo::text() const {
    std::string found;
    for (const Good good : goods) found += (found.empty() ? "" : " or ") + name_of(good);
    return found;
}

int most_mixed() {
    static const int most = static_cast<int>(table("goods", "MIX_MOST").integer());
    return most;
}

Value as_value(const Cargo& cargo) {
    if (!cargo.mixed()) return name_of(cargo.good());
    return listed(cargo.goods, [](Good good) { return name_of(good); });
}

Cargo cargo_from(const Value& read) {
    if (read.kind() == Value::Kind::TEXT) return named<Good>(read.text());
    std::vector<Good> goods;
    for (const Value& one : read.list()) goods.push_back(named<Good>(one.text()));
    if (goods.empty()) throw Wrong("A car has to take something");
    return Cargo(std::move(goods));
}

int base_generation() {
    static const int found = count("BASE_GENERATION");
    return found;
}

int generations() {
    static const int found = count("GENERATIONS");
    return found;
}

double car_size(Good good, int generation) {
    static const auto sizes = [] {
        const auto units = by_good(kept("CAR_UNITS"), number("CAR_CAPACITY"));
        std::vector<std::array<double, GOODS>> found(static_cast<std::size_t>(generations()) + 1);
        for (int each = 0; each <= generations(); ++each) {
            auto& row = found[static_cast<std::size_t>(each)];
            for (std::size_t i = 0; i < GOODS; ++i) row[i] = bigger(units[i], each - base_generation());
            for (const auto& [name, vehicle] : named_in("VEHICLES")) {
                const int first = static_cast<int>(vehicle[0].integer());
                row[at(named<Good>(name))] = each >= first ? bigger(vehicle[1].real(), each - first) : 0.0;
            }
        }
        return found;
    }();
    return sizes[static_cast<std::size_t>(generation)][at(good)];
}

double mixed_car_size(Good good, int generation) {
    static const auto most = by_good(kept("MIXED_CAR_MOST"), 0.0);
    const double size = car_size(good, generation);
    return most[at(good)] == 0.0 ? size : std::min(size, bigger(most[at(good)], generation - base_generation()));
}

double tare_of(Good good, int generation) {
    static const auto times = by_good(kept("TARE"), 1.0);
    static const std::vector<double> tares = reals("GENERATION_TARE");
    return tares[static_cast<std::size_t>(generation - 1)] * times[at(good)];
}

double unit_tonnes(Good good) {
    static const auto tonnes = [] {
        auto found = by_good(kept("GOOD_KG"), number("UNIT_KG"));
        for (double& one : found) one /= 1000.0;
        return found;
    }();
    return tonnes[at(good)];
}

double full_tonnes(Good good, double capacity, int generation) {
    return tare_of(good, generation) + capacity * unit_tonnes(good);
}

double car_length(Good good, int generation, bool maglev) {
    static const std::vector<double> cars = reals("CAR_LENGTHS"), coaches = reals("COACH_LENGTHS");
    static const double section = number("SECTION_LENGTH");
    const auto place = static_cast<std::size_t>(generation - 1);
    if (is_traveller(good)) return maglev ? section : coaches[place];
    return cars[place];
}

std::string unit_name(Good good, double amount) {
    const Value* names = kept("UNIT_NAMES").find(name_of(good));
    const bool one = whole(amount) == 1.0;
    if (names == nullptr) return one ? "crate" : "crates";
    return (*names)[one ? 0 : 1].text();
}

std::string amount_of(Good good, double amount) {
    static const std::vector<std::string> own = [] {
        std::vector<std::string> found;
        for (const Value& one : kept("SELF_COUNTED").list()) found.push_back(one.text());
        return found;
    }();
    const std::string counted = counted_as(amount) + " " + unit_name(good, amount);
    if (std::find(own.begin(), own.end(), name_of(good)) != own.end()) return counted;
    return counted + " of " + name_of(good);
}

std::string unit_label(Good good) {
    static const auto kilograms = by_good(kept("GOOD_KG"), number("UNIT_KG"));
    return name_of(good) + ": 1 " + unit_name(good, 1) + " = " + with_commas(kilograms[at(good)]) + " kg";
}

double Engine::kmh() const {
    static const double each = number("KMH_PER_SPEED");
    return speed * each;
}

double Engine::refuel_seconds(int behind) const {
    static const auto seconds = [] {
        std::map<Power, std::pair<double, double>> found;
        for (const auto& [name, both] : named_in("REFUEL_SECONDS"))
            found[named<Power>(name)] = {both[0].real(), both[1].real()};
        return found;
    }();
    const auto found = seconds.find(power);
    return found == seconds.end() ? 0.0 : found->second.first + found->second.second * behind;
}

bool Engine::outdates(const Engine& older) const {
    return line() == older.line() && electric() == older.electric() && maglev() == older.maglev() &&
           opens_at > older.opens_at;
}

const std::vector<Engine>& engines() {
    static const std::vector<Engine> found = [] {
        std::vector<Engine> all;
        for (const auto& [name, read] : named_in("ENGINES")) {
            Engine one;
            one.id = static_cast<int>(all.size());
            one.name = name;
            one.title = read["title"].text();
            one.year = static_cast<int>(read["year"].integer());
            one.speed = read["speed"].real();
            one.cars = static_cast<int>(read["cars"].integer());
            one.price = read["price"].real();
            one.opened_by = named<GoodsTile>(read["opens"][0].text());
            one.opens_at = static_cast<int>(read["opens"][1].integer());
            one.kind = named<EngineKind>(read["kind"].text());
            one.power = named<Power>(read["power"].text());
            one.pickup = read["pickup"].real();
            one.tank = read["tank"].real();
            one.wood = read["wood"].truth();
            one.fuel = one.wood ? Fuel::WOOD : named<Fuel>(kept("FUEL_OF")[name_of(one.power)].text());
            one.pull = read["pull"].real();
            one.top_generation = static_cast<int>(read["top_generation"].integer());
            one.fare = read["fare"].real();
            one.own_cars = static_cast<int>(read["own_cars"].integer());
            one.cell_cost = read["cell_cost"].real();
            one.length = kept("ENGINE_LENGTHS")[name].real();
            one.slowdown = one.maglev() ? 0.0 : kept("SLOWDOWN")[name_of(one.kind)].real();
            one.crew = static_cast<int>(kept("CREW")[name_of(one.kind)].integer());
            all.push_back(std::move(one));
        }
        return all;
    }();
    return found;
}

const Engine* find_engine(std::string_view name) {
    static const auto places = [] {
        std::unordered_map<std::string_view, const Engine*> found;
        for (const Engine& one : engines()) found.emplace(one.name, &one);
        return found;
    }();
    const auto found = places.find(name);
    return found == places.end() ? nullptr : found->second;
}

const Engine& engine_named(std::string_view name) {
    if (const Engine* found = find_engine(name)) return *found;
    throw Wrong("There is no engine \"" + std::string(name) + "\"");
}

const Engine& first_engine() {
    static const Engine& found = engine_named(kept("FIRST_ENGINE").text());
    return found;
}

std::optional<Category> category_of(const Engine& engine) {
    const Value* found = table("train_names", "CATEGORIES").find(name_of(engine.kind));
    return found == nullptr ? std::nullopt : std::optional(named<Category>(found->text()));
}

}  // namespace rail
