// Everything on the map that trades, laid out for it: the buildings of one kind in one cell as one group,
// what each group takes and makes, who wants each need and who makes each good, and what each station
// reaches. Groups keep what they hold and what the last month brought them as long as they stand
// (railroads.sim.economy, trade).
#pragma once

#include <array>
#include <limits>
#include <map>
#include <optional>
#include <span>
#include <utility>
#include <vector>

#include "../building/stations.hpp"
#include "../constructions.hpp"
#include "kinds.hpp"
#include "making.hpp"
#include "ports.hpp"

namespace rail {

// Places next to one another in a list, up to but without the last.
struct Slice {
    int first = 0, last = 0;
};

// How little of an amount a difference comes to that is only the rounding of what a save keeps.
constexpr double DUST = 1e-6;

// What a group takes of one need.
struct Want {
    Need need{};
    int group = 0;
    int buyer = 0;         // its cell's place among those wanting the need
    bool asks = false;     // for it this year; without that it only keeps what it still holds
    bool stocked = false;  // kept for making things, as much of it as `most`
    double month = 0.0;    // it needs in a month
    double more = 0.0;     // it has room for beyond that, as ports do for what they ship
    double most = 0.0;
    double bonus = 0.0;  // of `month`, what only adds to its satisfaction

    double stock = 0.0;
    double taken = 0.0;  // this month, as trains brought it
    // Last month: what it got of what it wanted, and how much of that the buildings around handed out.
    double got = 0.0;
    double wanted = std::numeric_limits<double>::infinity();
    double local = 0.0;

    // What it wants of a month's trade, and what stations may still hand it before the next: no more than
    // the buildings around left it short of, so that no train takes their place.
    double wants() const { return asks ? std::max(stocked ? most - stock : month + more - taken, 0.0) : 0.0; }
    double wants_now() const { return std::max(std::min(wants(), std::max(wanted - local, 0.0) - taken), 0.0); }
    double lacked() const { return wanted - got > DUST * wanted ? wanted - got : 0.0; }  // last month
};

// What a group makes of one good.
struct Make {
    Good good{};
    int group = 0;
    int seller = 0;    // its cell's place among those making the good
    bool other = false;  // by the works' other recipe
    double most = 0.0;   // in a month
    // Last month: the most it could make, what it had to give, what of that went, and what of the player's
    // part went into stations.
    double could = 0.0, offered = 0.0, given = 0.0, sent = 0.0;
    double mine = 0.0;  // of what it offers, the player's part no station was asked to take yet

    double left() const { return offered - given > DUST * offered ? offered - given : 0.0; }  // last month
};

struct Group {
    BuildingKind kind{};
    Cell cell;
    int spot = 0;
    double count = 0.0;  // none where all are gone since the last month's trade: what they had stays till the next
    const KindYear* rules = nullptr;
    Slice wants, makes;
    double owned = 0.0;     // the player's share of them,
    double first = 0.0;     // and the share stations serve before everyone else's
    bool reserved = false;  // the player's part of what they make waits for the player's trains
    // Whether they had a month of trade; and in the last one how much they must get and could make in
    // all, and how satisfied what came and went of it left them, nothing where they want nothing.
    bool traded = false;
    double wanted = 0.0;
    std::optional<double> satisfaction;
};

class Market {
public:
    explicit Market(const Land& land);

    // The groups wanting a need, or making a good, in one cell.
    struct Buyer {
        int spot = 0;
        Slice takers;          // of Market::takers
        bool stocks = false;  // whether any of them keeps a stock of it
    };
    struct Seller {
        int spot = 0;
        double most = 0.0;  // it can make in a month
        double offered = 0.0, sold = 0.0;
    };
    // A buyer or a seller, by its place, and how many cells from a station it is.
    struct Reached {
        int place = 0;
        int away = 0;
    };
    // What a station reaches, the nearest first.
    struct Post {
        Reach reach;
        std::vector<int> groups;               // it hands goods out to, those of a kind together
        By<Need, std::vector<Reached>> near;   // of them, the buyers of each need
        By<Good, std::vector<Reached>> far;    // the sellers of each good it gathers from
    };

    // Lays everything out anew where anything changed, and says whether it did; a new month asks for it
    // where there are ports, as they give and take something else every month, and where buildings are gone.
    bool lay_out(const Constructions& built, const Kinds& kinds, const Ports& ports, int year, bool new_month);
    // The same from a save, where these traded last month, by cell: what is gone since, for a group of none, and
    // the ports.
    struct Had {
        Cell cell;
        BuildingKind kind{};
        std::vector<Need> needs;
        std::vector<Good> goods;
    };
    void lay_out_again(const Constructions& built, const Kinds& kinds, const Ports& ports, int year, const std::vector<Had>& had);
    // Holds what is new in a cell where others traded last month back from what trains bring until the month
    // turns, as nothing was wanted for it there; where nobody traded, or none of its kind anywhere, it takes all it
    // has room for.
    void hold_back_new();
    const Post& post(Cell station, Reach reach, const Constructions& built);
    // The buildings of some cells, given in order, apart from all others with what they hold and had: to try
    // a month's trade on.
    Market apart(const std::vector<Cell>& cells, const Constructions& built, const Kinds& kinds, const Ports& ports) const;
    // Forgets the rules of the year, as the boards turn.
    void forget() { year_ = 0; }

    std::vector<Group> groups;  // cell by cell, the kinds in one in the order of the tables
    std::vector<Want> wants;    // group by group
    std::vector<Make> makes;
    By<Need, std::vector<int>> takers;  // of each need, cell by cell
    By<Need, std::vector<Buyer>> buyers;
    By<Good, std::vector<int>> makers;
    By<Good, std::vector<Seller>> sellers;
    By<BuildingKind, std::vector<int>> of_kind;  // the groups of each, cell by cell

    Group* find(BuildingKind kind, Cell cell);
    const Group* find(BuildingKind kind, Cell cell) const { return const_cast<Market*>(this)->find(kind, cell); }
    Slice groups_at(Cell cell) const { return groups_on(spot(cell)); }
    Slice groups_on(int spot) const;
    Want* want_of(const Group& group, Need need);
    const Want* want_of(const Group& group, Need need) const { return const_cast<Market*>(this)->want_of(group, need); }
    Make* make_of(const Group& group, Good good);
    const Make* make_of(const Group& group, Good good) const { return const_cast<Market*>(this)->make_of(group, good); }
    // Whether a group takes a good, or makes it; work where there is none.
    bool takes(const Group& group, std::optional<Good> good) const;
    bool gives(const Group& group, std::optional<Good> good) const;

    // Works out how satisfied a group is with what it got and gave.
    void weigh(Group& group);

    // Cells by their place on the map with a rim round it, so that nothing near a cell lies off it.
    int spot(Cell cell) const { return (cell.row + rim_) * width_ + cell.col + rim_; }
    Cell cell(int spot) const { return {spot / width_ - rim_, spot % width_ - rim_}; }
    int number(int spot) const { return land_.grid().flat(cell(spot)); }  // of its cell on the map
    int spots() const { return width_ * (land_.grid().rows() + 2 * rim_); }
    // The steps from a spot to every one as far as goods go by themselves, the nearest first, and where
    // those of each distance start and the last end.
    const std::vector<int>& steps(int spot) const { return steps_[static_cast<std::size_t>((spot / width_ - rim_) & 1)]; }
    const std::vector<int>& starts() const { return starts_; }

private:
    // What one building of a kind wants and makes this year.
    struct Pattern {
        std::vector<Want> wants;
        std::vector<Make> makes;
    };
    const Pattern& pattern(BuildingKind kind, const Kinds& kinds);
    struct Rows {
        std::vector<Group> groups;
        std::vector<Want> wants;
        std::vector<Make> makes;
    };
    void clear();
    // Puts in the buildings of a cell, and of each kind that was there before and is gone a group of none.
    void add_all(Cell cell, const Constructions& built, const Kinds& kinds, const Ports& ports, const Rows& before = {}, Slice were = {});
    void add(BuildingKind kind, Cell cell, int count, const Kinds& kinds, const Ports& ports, const Rows& before, const Group* had);
    // Puts in all a group takes and makes, a port as its ships come and go too.
    void fill(Group& group, const Kinds& kinds, const Ports& ports, std::vector<Want>& taken, std::vector<Make>& made);
    void list(Group& group);
    // Counts what the ports give and take this month where they stand; whether that did, as it does
    // unless one gives or takes another good than before.
    bool turn_ports(const Kinds& kinds, const Ports& ports);
    void lay_out_after(const Rows& before, const Constructions& built, const Kinds& kinds, const Ports& ports, bool keep_gone);
    void keep_from(const auto& before);  // what groups standing still held and had there

    const Land& land_;
    int rim_, width_;
    std::array<std::vector<int>, 2> steps_;
    std::vector<int> starts_;
    By<BuildingKind, std::optional<Pattern>> patterns_;
    Stock got_;  // by the group being weighed
    std::vector<int> first_on_;  // the first group on each spot, or -1
    std::map<Cell, Post> posts_;
    bool any_gone_ = false;
    int year_ = 0;
    int version_ = -1;
};

// The needs a good meets, in the order a month's trade hands it out; those only wires meet.
const std::vector<Need>& meets(Good good);
bool is_by_wire(Need need);
bool trades(BuildingKind kind);  // whether it takes or makes anything at all

}  // namespace rail
