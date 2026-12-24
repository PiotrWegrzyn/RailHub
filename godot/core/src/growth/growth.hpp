// How the world grows by itself, a month at a time (railroads.sim.growth): buildings come up where the odds are,
// spread, merge into bigger ones and die out, supply levels put theirs up, forests come and go, and history and
// one-off buildings do their part. How likely each comes up where is Odds; this is what is done with it.
#pragma once

#include <map>
#include <optional>
#include <set>
#include <utility>
#include <vector>

#include "../building/room.hpp"
#include "../game.hpp"
#include "../money/by.hpp"
#include "lines.hpp"
#include "luck.hpp"
#include "novelties.hpp"
#include "odds.hpp"
#include "census.hpp"

namespace rail {

class Boards;
class Trade;

// How a map grows: as in play, or as the years before play and land just bought do.
struct GrowthRule {
    int trade_every = 1, forests_every = 1;  // months
    std::optional<std::set<BuildingKind>> top_ups;  // the first kinds the map keeps a few of, nothing for all
    double orders_share = 1.0;                      // of what supply levels put up that comes up
    bool history = true;                            // whether wars and the like do their part
};

class Growth final : public Module {
public:
    explicit Growth(Game& game);

    // What a start keeps of growth where it only begins: its luck, one-off buildings and military ground.
    static Value begun(const Luck& luck, const Value& novelties, const std::set<Cell>& garrisons);
    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void moved(Dict& saved, const Move& move) const override;
    // Fields that towns have grown over go before the month's trade.
    void begins(const Turn& turn) override;
    void month(const Turn& turn) override;
    void acted() override { follow(); }

    GrowthRule rule;

    // Everything as it stands, whoever built or cleared something since it last looked.
    const Census& census() const;
    const Odds& odds() const;
    const Land& land() const { return land_; }
    const Constructions& built() const { return built_; }
    const Grid& grid() const { return land_.grid(); }
    Luck& luck() { return luck_; }
    int year() const;
    int land_cells() const { return land_cells_; }

    // Puts up a building no line grew, and pulls one down: how many shares of it the player owned.
    void build(const Building& building);
    int take_down(const Building& building);

    // Whether a line has opened: its year, its era and the demand level that opens it.
    bool is_open(const Line& line) const;
    // For each main input a works must have, the kinds of building making it, any of which will do.
    const std::vector<std::vector<BuildingKind>>& inputs_of(BuildingKind kind) const;
    // Whether something on the map makes each of them, as it was when first asked this month.
    bool has_inputs(const Line& line) const;
    // How many of a line's first kind its buildings stand for, each merged one as all those merged into it.
    int as_many_as_first(const Line& line) const;
    // The fewest of its first kind the map keeps once it has opened.
    int least_of(const Line& line) const;
    // Whether its needs around a cell are met; whether its own caps let one more of its first kind go up there,
    // and the same but for what the cell itself holds; and whether one, or another of its kinds, can as it stands.
    bool meets_needs(const Line& line, int flat) const;
    bool allows(const Line& line, Cell cell) const;
    bool allows_around(const Line& line, Cell cell) const;
    bool fits(const Line& line, Cell cell, std::optional<BuildingKind> kind = std::nullopt) const;
    // What the player's part of a line's buildings multiplies its chances by, in each cell they own any in.
    using OwnerFactors = std::map<int, double>;
    OwnerFactors owner_factors(const Line& line) const;
    double owner_factor(const Line& line, int flat) const;
    // The chance of a turn on the line in a cell this month: nothing where it lacks what it needs around it.
    double chance(const Line& line, int flat) const;

    // Whether a supply level could put up each kind now, and the share of a tile's draws each kind of its pool has,
    // those that can't come up at nothing.
    By<BuildingKind, bool> orderable() const;
    bool is_plant_orderable(BuildingKind kind) const;

    const Novelties& novelties() const { return novelties_; }
    int disbanded() const { return disbanded_; }  // military buildings pulled down as a war ended this month
    const std::set<Cell>& garrisons() const { return garrisons_; }  // military ground

    // before_play.cpp: a map begun with nothing on it lives through so many months at a step, first with military
    // ground laid out and last with soldiers on it; and a game that begins has a month of trade behind it.
    void lay_garrisons();
    void live_through(int months);
    void muster_garrisons();
    void trade_first();

    // What the month put up and took down: how many more of a kind in a cell, in the order each first changed.
    using Changes = std::vector<std::pair<Building, int>>;
    const Changes& changes() const { return changes_; }

private:
    friend class Novelties;

    // growth.cpp
    void live_on_trade();
    void follow() const;
    void count_all();
    void changed(int flat, BuildingKind kind, int many);
    void grow(int months);
    std::vector<int> hits(const Line& line, std::optional<int> tries, int months, const OwnerFactors& owned = {});
    bool stands(BuildingKind kind) const;  // on the map, as it was when first asked this month

    // putting.cpp: coming up, merging, rising, being crowded out, starving
    int pull_down(Cell cell, BuildingKind kind, int many);
    void crowd_out();
    void turn(const Line& line, Cell cell);
    bool put_near(Cell cell, const Line& line, int most, bool nearest_first, Cell& at);
    void merge_after(Cell cell, const Line& line, BuildingKind kind);
    bool merge_step(Cell& cell, const Line*& line, BuildingKind& kind);
    std::vector<Cell> best_suited(const Line& line, std::vector<Cell> cells) const;
    int around(BuildingKind kind, const std::vector<Cell>& cells) const;
    std::vector<Cell> cells_within(Cell cell, int steps) const;
    struct Taken {
        Cell cell;
        BuildingKind kind{};
        int many = 0;
    };
    bool gather_into(Cell cell, const std::vector<BuildingKind>& homes, BuildingKind into);
    bool replace(Cell cell, const std::vector<Cell>& area, BuildingKind kind, int wanted, BuildingKind into);
    bool put_in(Cell cell, const std::vector<Taken>& plan, BuildingKind into);
    void clear(Cell cell, int units);
    void raise_buildings();
    // What a month of trade left the buildings of a cell and a kind with, before any of them came or went.
    struct Traded {
        int flat = 0;
        BuildingKind kind{};
        double share = 0.0;
        bool starving = false;
    };
    std::vector<Traded> traded() const;
    void die_out(const std::vector<Traded>& month);
    void count_served(const std::vector<Traded>& month);

    // orders.cpp: what supply levels put up and close, and the few the map keeps
    void order();
    void put_up(GoodsTile tile, int many, bool big);
    void close(GoodsTile tile, int many);
    std::vector<BuildingKind> orderable_of(GoodsTile tile) const;
    bool is_orderable(const Line& line) const;
    bool ordered(BuildingKind kind, bool big);
    void put_ordered(const Line& line, Cell cell, BuildingKind kind);
    std::optional<Cell> drawn(const Line& line, std::optional<BuildingKind> kind = std::nullopt);
    void top_up();

    // plants.cpp: power plants
    void build_power_plants();
    std::optional<Cell> site_of_plant(BuildingKind kind) const;

    // history.cpp
    void happen(const Turn& turn);
    void new_garrisons();
    void muster(const std::vector<Cell>& patch);
    void disband();
    void fell_towers(int count);
    void open_gun_factories();

    // forests.cpp
    void change_forests(int months);
    void next_camp(Cell closed);

    // growth_api.cpp
    void enter_odds(Api& api);
    void enter_changes(Api& api);

    Game& game_;
    Land& land_;
    Constructions& built_;
    mutable Census census_;
    mutable Odds odds_;
    Room room_;
    Luck luck_;
    Novelties novelties_;
    bool grows_ = false;  // a map that came without what growth keeps stands still
    int land_cells_ = 0;
    mutable int version_ = -1;  // of what is built, as it last looked

    struct Starved {
        int months = 0, fewest = 0;
    };
    mutable By<BuildingKind, std::map<int, Starved>> starving_;
    int died_out_ = 0;
    std::optional<int> ordered_year_;
    std::set<BuildingKind> known_;
    std::set<GoodsTile> ordering_;
    std::vector<Cell> gun_factories_;
    std::set<Cell> garrisons_;
    int disbanded_ = 0;

    mutable bool noting_ = false;
    mutable Changes changes_;
    mutable std::map<std::pair<Cell, BuildingKind>, std::size_t> noted_;
    mutable int stood_month_ = -1;
    mutable By<BuildingKind, std::optional<bool>> stood_;
    mutable int inputs_year_ = 0;
    mutable By<BuildingKind, std::optional<std::vector<std::vector<BuildingKind>>>> inputs_;
};

}  // namespace rail
