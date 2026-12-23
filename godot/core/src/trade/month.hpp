// A month of trade, worked out need by need in the order of the chain: what every group is offered, takes
// in, makes and gives away, first by what the buildings around hand out on their own and then by what
// stations do, and how satisfied that leaves it (railroads.sim.economy.MonthOfTrade).
#pragma once

#include <cstddef>
#include <optional>
#include <utility>
#include <variant>
#include <vector>

#include "hand_outs.hpp"
#include "market.hpp"
#include "store.hpp"

namespace rail {

// The month's trade a step at a time: a need is served, or a kind of works makes what it can.
using Step = std::variant<Need, BuildingKind>;
const std::vector<Step>& pipeline();

// A station as the month's trade finds it, and what it handed out and took in.
struct StationMonth {
    Cell station;
    const Market::Post* post = nullptr;
    Goods brought;      // it can hand out
    Goods room;         // it has left
    Goods trains_room;  // the trains waiting to load at it have left

    Goods handed;
    Tally<TakenFor> handed_for;
    // What nobody around took, and of what the player's own buildings made what it can hand out and what
    // waits for the player's trains.
    Goods gathered, owned_brought, owned_reserved;
};

// Shares goods out between sellers and buyers all as far apart.
class Sharing {
public:
    struct Pair {
        int seller = 0, buyer = 0;
        int step = 0;       // that led from one to the other
        double most = 0.0;  // that can go between them
        double sent = 0.0;
    };
    // Every seller shares what it has `left` among its buyers by how much they still want; how many
    // buyers that filled. Each pair has to have and want something.
    int share(std::vector<Pair>& pairs, std::vector<double>& left, std::vector<double>& wants);

private:
    std::vector<double> asked_, gone_;      // of each seller
    std::vector<double> arriving_, came_;  // to each buyer
};

class MonthOfTrade {
public:
    MonthOfTrade(Market& market, const Boards& boards, std::vector<StationMonth>& stations);

    // Counts what a station handed out among what went this month, to works that stock up on it or not:
    // here and, before the month's trade, as trains brought it.
    void count(Need need, const Sent& sent, bool stocks);
    // The month up to what the stations gathered.
    void exchange();
    // What every group got and gave of it, and what it has left.
    void settle();

    HandOuts went;
    std::vector<Source> came;  // of it, to works keeping a stock of what it meets

private:
    // What went between two cells for a need already, by the step between them and the one it was
    // looked for from.
    struct Passed {
        struct Pair {
            int step, walker;
            double amount;
        };
        std::vector<Pair> pairs;
        bool by_sellers = false;
    };
    struct Walker {
        int place, spot;
        const int* steps;
    };
    // What works stock up on, by the step it came and the one it came from, the same whichever side
    // looked for the other.
    struct Arrived {
        std::pair<std::ptrdiff_t, int> place;
        Source source;
    };

    void begin();
    void offer(Make& make, double amount);
    void produce(BuildingKind kind);
    void serve(Need need);
    void split(Need need, bool first);
    void sell_around(Need need, Good good, Passed& passed, bool again);
    void walk(const std::vector<double>& shares, Need need, std::optional<Good> good, Passed* passed);
    void hand_out(Need need, Good good);
    bool holds_any(const std::vector<Good>& goods) const;
    void gather_owned(Good good);
    void gather(Good good);
    void take_in(Good good);
    void keep_owned(StationMonth& station, Good good, double amount, bool reserved);
    void use_up(const Group& group, const std::vector<std::pair<Good, Amounts<Need>>>& uses);
    void work();
    int number(int spot) const;

    Market& market_;
    const Boards& boards_;
    std::vector<StationMonth>& stations_;
    std::vector<std::vector<std::pair<Good, Amounts<Need>>>> uses_;  // of each group working by a recipe
    bool any_first_ = false;
    By<Good, bool> any_owned_;
    Stock scratch_;

    // The need being served: what each taker asks for, and what each buyer's groups want, must have, got,
    // got from around, and the same for the player's own.
    std::vector<double> asked_, all_, musts_, received_, local_, mine_all_, mine_musts_, mine_, before_;
    std::vector<double> wants_;  // of each buyer now
    int wanting_ = 0;            // how many of them still want any
    // The good being shared out: what each seller has left, what a buyer's part of it is worked out from,
    // and the sellers with any left.
    std::vector<double> left_, month_;
    std::vector<int> selling_, seller_spots_;
    std::vector<double> rooms_;
    std::vector<std::size_t> next_;
    std::vector<int> buyer_on_, seller_on_;  // each spot, or -1
    std::vector<Walker> walkers_;
    std::vector<Sharing::Pair> pairs_;
    std::vector<Arrived> arrived_;
    Sharing sharing_;
};

}  // namespace rail
