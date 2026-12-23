// The engines that can be bought and the cars behind them: what each engine pulls, how fast and how
// far it runs, and how much of each good a car of each generation holds and weighs
// (railroads.sim.trains). The numbers are in data/tables/trains.json.
#pragma once

#include <optional>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "../money/goods.hpp"
#include "../names.gen.hpp"
#include "../value.hpp"

namespace rail {

// ---- goods aboard

// How much of some cargo came from each station, in the order each first came; no cell where that
// is not known.
using Origin = std::optional<Cell>;
using Parcels = std::vector<std::pair<Origin, double>>;
void add_parcels(Parcels& parcels, Origin origin, double amount);
// Takes `amount` evenly out of parcels of cargo holding `total` in all.
Parcels take_parcels(Parcels& parcels, double amount, double total);
Value as_value(const Parcels& parcels);
Parcels parcels_from(const Value& read);

// What a stop asks for a car of: one good, or whichever of a few the player picked.
struct Cargo {
    std::vector<Good> goods;

    Cargo() = default;
    Cargo(Good good) : goods{good} {}
    explicit Cargo(std::vector<Good> several) : goods(std::move(several)) {}
    bool mixed() const { return goods.size() > 1; }
    Good good() const { return goods.front(); }
    bool takes(Good good) const;
    Cargo with(Good good) const;
    Cargo without(Good good) const;
    std::string text() const;  // "coal", "coal or iron ore"
    bool operator==(const Cargo&) const = default;
};
int most_mixed();                      // how many goods a car can take at the most
Value as_value(const Cargo& cargo);    // the good, or a list of them
Cargo cargo_from(const Value& read);

// ---- cars

int base_generation();  // the wagons of 1850, which the sizes are for
int generations();
// How much of a good one car of a generation carries; nothing before the good's first generation.
double car_size(Good good, int generation);
double mixed_car_size(Good good, int generation);  // one of a car of several goods
double tare_of(Good good, int generation);         // an empty car's tonnes
double unit_tonnes(Good good);
double full_tonnes(Good good, double capacity, int generation);
double car_length(Good good, int generation, bool maglev = false);  // on the map, in cells
std::string unit_name(Good good, double amount = 2.0);              // "sack", "sacks"
std::string amount_of(Good good, double amount);                    // "89 sacks of coal"
std::string unit_label(Good good);                                  // "coal: 1 sack = 100 kg"

// ---- engines

struct Engine {
    int id = 0;        // its place among them all
    std::string name;  // what the rules know it by: "planet"
    std::string title;
    int year = 0;
    double speed = 0.0;  // against KMH_PER_SPEED
    int cars = 0;        // how many it pulls, an express's without its dining car
    double price = 0.0;
    GoodsTile opened_by{};  // the supply tile and its level that put it on sale
    int opens_at = 0;
    EngineKind kind{};
    Power power{};
    Fuel fuel{};
    double pickup = 0.0;  // seconds of play from a stand to full speed
    double tank = 0.0;    // cells it runs without taking on fuel; 0 for no end
    bool wood = false;
    double pull = 0.0;  // the most it pulls, in tonnes
    int top_generation = 0;
    double fare = 1.0;
    int own_cars = 0;  // of its cars, how many are the unit itself
    double cell_cost = 0.0;
    double length = 0.0;    // on the map, in cells
    double slowdown = 0.0;  // the share of its speed it loses pulling all it can
    int crew = 0;

    bool electric() const { return power == Power::ELECTRIC; }
    bool maglev() const { return power == Power::MAGLEV; }
    bool express() const { return kind == EngineKind::EXPRESS; }
    bool travellers_only() const { return kind == EngineKind::REGIONAL || kind == EngineKind::EXPRESS; }
    double kmh() const;
    double refuel_seconds(int cars) const;
    EngineKind line() const { return kind == EngineKind::PIONEER ? EngineKind::GENERAL : kind; }
    // Whether it is a newer one of the same line for the same track.
    bool outdates(const Engine& older) const;
    int hauls() const { return cars + (express() ? 1 : 0); }  // the dining car too
};

const std::vector<Engine>& engines();
const Engine& engine_named(std::string_view name);
const Engine* find_engine(std::string_view name);
const Engine& first_engine();
std::optional<Category> category_of(const Engine& engine);

}  // namespace rail
