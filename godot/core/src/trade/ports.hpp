// Ports (railroads.sim.ports): the goods each one draws, gives and takes, the good the owner of a mega port
// picks, and what the player ships between the ports they control.
#pragma once

#include <functional>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "../constructions.hpp"
#include "../money/boards.hpp"
#include "kinds.hpp"

namespace rail {

// A good a port gives or takes, of a tier, drawn or picked by its owner.
struct Slot {
    Good good{};
    Tier tier{};
    bool gives = false;
    bool picked = false;
};

struct Port {
    // What it gives, takes and has room to store of what it ships in a month.
    struct Trading {
        Amounts<Good> gives;
        Amounts<Need> takes, stores;
    };
    std::vector<Slot> slots;
    std::vector<std::pair<Good, Cell>> ships;  // what it ships, and to where
    Amounts<Good> store;                       // it holds to ship
    Amounts<Good> landed;                      // from ships, to give out
    Trading month;  // this month, as its trade began: ships and picks since count from the next one on
};

Need need_of(Good good);  // the need a port takes a good by

class Ports {
public:
    using Controls = std::function<bool(Cell, BuildingKind)>;  // whether the player does

    Ports(const Land& land, const Constructions& built, const Boards& boards, const Kinds& kinds, Controls controls)
        : land_(land), built_(built), boards_(boards), kinds_(kinds), controls_(std::move(controls)) {}
    void load(const Value& read);
    Value value() const;

    std::optional<BuildingKind> kind_at(Cell cell) const;
    const Port* at(Cell cell) const;  // none before it draws its goods
    const std::vector<std::pair<Cell, Port>>& all() const;
    // Every port with no goods yet, as on land just bought, draws them: as a month begins, to trade from then on,
    // or already when the player looks at one or at what it gives and takes.
    void draw_new() const;
    const Port* looked_at(Cell cell) const;

    double amount(const Slot& slot) const;  // it gives or takes in a month this year
    double load_of(Good good) const;        // a ship carries in a month this year
    // Has every port trade for a month in what it gives, takes and has room for now.
    void begin_month();
    // What the port in a cell gives a month as it stands, landed from ships too, takes, and has room to store
    // of what it ships.
    Amounts<Good> gives_at(Cell cell) const;
    Amounts<Need> takes_at(Cell cell) const;
    Amounts<Need> stores_at(Cell cell) const;

    using Tiered = std::pair<Good, Tier>;
    std::vector<Tiered> pick_choices() const;  // every good in the game now
    std::vector<Good> ship_choices() const;
    bool can_pick(Cell cell) const;
    // Picks what a mega port of the player's gives besides, or nothing; why not, if it can't.
    Problem pick(Cell cell, std::optional<Tiered> good);
    std::vector<Cell> controlled() const;
    // Ships a good to another of the player's ports, or no longer; why not, if it can't.
    Problem ship(Cell cell, Good good, std::optional<Cell> to);
    static int most_ships(BuildingKind kind);

    // The port in a cell as it goes to merge with others, and the one they make there: all their goods, what they
    // ship and hold, and one more good it gives. Ships sailing to any of them sail to it instead.
    std::optional<Port> take(Cell cell);
    void merge(Cell cell, BuildingKind kind, const std::vector<std::pair<Cell, Port>>& parts);

    // How much of a need a port got in the month's trade, and how much of a good went out of all it
    // offered.
    struct Went {
        std::function<double(Cell, Need)> got;
        std::function<std::optional<double>(Cell, Good)> share_gone;
    };
    void settle(const Went& went);

private:
    // Forgets the ports pulled down since it last looked, and goes on with those moved aside where they
    // stand now.
    void follow() const;
    Port* find(Cell cell);
    void sail();
    // The goods of a port of a size, as if it had merged from ports that drew theirs in this cell; `made` is what
    // is made near it a month.
    std::vector<Slot> drawn(BuildingKind kind, Cell cell, const By<Good, double>& made, std::uint32_t salt = 0) const;
    By<Good, double> made_near(Cell cell) const;

    const Land& land_;
    const Constructions& built_;
    const Boards& boards_;
    const Kinds& kinds_;
    Controls controls_;
    mutable std::vector<std::pair<Cell, Port>> at_;  // in the order their ships sail
    mutable int version_ = 0;                        // of what is built, as it last looked,
    mutable int all_drawn_ = -1;                     // and as every port there was had its goods
};

}  // namespace rail
