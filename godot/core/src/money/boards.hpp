// The boards of supply and demand (railroads.sim.tiles): how the world's making and wanting of goods
// grows from year to year, what a unit of each good earns for it, which era the world is in, and what
// its levels open: engines, bridges, wires, guideways, wagons, buyers and kinds of building.
#pragma once

#include <map>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "../game.hpp"
#include "by.hpp"

namespace rail {

// The tile a good belongs to; nothing for faith, entertainment and planes.
std::optional<GoodsTile> tile_of(Good good);
const std::vector<Good>& goods_of(GoodsTile tile);

// The era a good, a need or a kind of building comes in, from 1.
int good_era(Good good);
int need_era(Need need);
int kind_era(BuildingKind kind);
int last_era();
// From when a kind of building takes a need, in a few words: the demand level that opens it, the era of
// its goods or its year; "" for always.
std::string opened_from(BuildingKind kind, Need need);

// The boards of one year.
struct YearBoards {
    By<GoodsTile, int> supply, demand;    // 0 where the tile has not come
    By<GoodsTile, double> made, wanted;  // how many times its base, 1 where the tile has not come
    int era = 1;
    double markup = 1.0;

    YearBoards() : made(1.0), wanted(1.0) {}

    int level(Board board, GoodsTile tile) const { return board == Board::SUPPLY ? supply[tile] : demand[tile]; }
    double make_factor(Good good) const;
    double want_factor(Need need) const;  // the average over the tiles of the goods meeting it
    double price(Good good) const;        // how many times its base price a unit fetches
    int wagons() const;                   // the generation of wagons, which is also the era prices go by
};

class Boards final : public Module {
public:
    explicit Boards(Game& game);

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    bool waits(const Turn& turn) const override { return turn.new_year() && turn.year > confirmed_; }
    void month(const Turn& turn) override;

    // The last year begun, or the one before play that the world has come to (stand_at).
    int year() const { return standing_ ? *standing_ : years_.empty() ? 0 : years_.rbegin()->first; }
    const YearBoards& now() const { return of_year(year()); }
    const YearBoards& of_year(int year) const;  // the nearest year there is
    int era() const { return now().era; }
    int wagons() const { return now().wagons(); }
    int era_year(int era) const;  // the year an era came, 0 for the first and those to come
    bool era_come(int era, int year) const { return era <= 1 || of_year(year).era >= era; }
    // The boards as the world grows by itself, every year the lowest tiles, up to a year; and the year among those
    // it stands at while a map grows.
    void turn_until(int year);
    void stand_at(int year) { standing_ = year; }
    // Has every good fetch so many times its price, in every year so far and to come.
    void mark_up(double markup);
    // What the boards changed as the year began, in words for the player.
    const std::vector<std::string>& news() const { return news_; }

    double price(Good good) const { return now().price(good); }
    // What a unit sells for, and what carrying one to a building that takes it earns.
    double market_price(Good good) const;
    double freight(Good good) const;

    // What is open now.
    bool engine_open(std::string_view engine) const;
    bool electric_open() const;
    bool maglev_open() const;
    bool quadruple_open() const;
    bool mixed_cars_open() const;
    bool bridge_open(Bridge bridge) const;
    std::vector<std::string> engines() const;  // on sale, in the order of the table

    // What is open in a year.
    bool good_exists(Good good, int year) const { return era_come(good_era(good), year); }
    bool need_exists(Need need, int year) const;
    // Whether a kind of building takes a need, and whether it can come up, as far as the demand
    // board goes.
    bool takes(BuildingKind kind, Need need, int year) const;
    bool kind_opened(BuildingKind kind, int year) const;
    // The goods meeting a need, the most valuable first, without those that no longer do.
    std::vector<Good> handed_out(Need need, int year) const;
    bool dropped(Need need, Good good, int year) const;
    // How many times its base buyers wanted of a need when a kind of building came with its era.
    double entry_want(BuildingKind kind, Need need) const;

    // The cards: the tiles picked to go up as the next year begins.
    int picks_left(Board board) const;
    bool can_pick(Board board, GoodsTile tile) const;
    bool pick(Board board, GoodsTile tile);
    void unpick(Board board, GoodsTile tile);  // with the picks after it that it allowed
    bool can_confirm(Board board) const;       // all picked, or none left that can be

private:
    using Levels = By<GoodsTile, int>;

    Levels& levels(Board board) { return board == Board::SUPPLY ? supply_ : demand_; }
    const Levels& levels(Board board) const { return board == Board::SUPPLY ? supply_ : demand_; }
    const Levels& entries(Board board) const { return board == Board::SUPPLY ? supply_entry_ : demand_entry_; }
    std::vector<GoodsTile>& picks(Board board) { return picks_[static_cast<std::size_t>(board)]; }
    const std::vector<GoodsTile>& picks(Board board) const { return picks_[static_cast<std::size_t>(board)]; }

    Levels planned(Board board) const;  // once the picks so far go up
    double planned_price(GoodsTile tile, const Levels& supply, const Levels& demand) const;
    void turn(int year);
    Value cards(Board board) const;
    Value boards() const;
    int era_start(Board board) const;

    Game& game_;
    Levels supply_, demand_, supply_entry_, demand_entry_;
    std::map<int, YearBoards> years_;
    // The year asked for last, as rules ask for the same one many thousand times a frame.
    mutable std::pair<int, const YearBoards*> asked_ = {0, nullptr};
    std::map<int, int> era_years_;
    std::array<std::vector<GoodsTile>, 2> picks_;
    std::vector<std::string> news_;
    int era_ = 1;
    double markup_ = 1.0;
    bool all_open_ = false;
    int confirmed_ = 0;
    std::optional<int> standing_;
};

}  // namespace rail
