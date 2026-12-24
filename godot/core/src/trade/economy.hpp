// The economy of the map from month to month: what the buildings hold, make and take, how the last
// month's trade left them, and what stations hand them between two months (railroads.sim.economy,
// station_trade).
#pragma once

#include <array>
#include <optional>
#include <utility>
#include <vector>

#include "../game.hpp"
#include "demand.hpp"
#include "hand_outs.hpp"
#include "market.hpp"
#include "month.hpp"
#include "owners.hpp"

namespace rail {

using Load = std::pair<Good, double>;

class Economy {
public:
    Economy(const Game& game, const Kinds& kinds, const Ports& ports, const Owners& owners)
        : game_(game), kinds_(kinds), ports_(ports), owners_(owners), market_(game.land) {}

    void load(const Value& read);
    Value value() const { return value(kinds_); }
    // The same to be read where other rules hold, as on a bigger map whose middle lies in another part of the world.
    Value value(const Kinds& rules) const;
    static void move(Dict& saved, const Move& move);  // what value() gave onto a bigger map
    void forget() { market_.forget(); }  // the rules of the year, as the boards turn

    // Everything on the map that trades, as it stands now, and what a station reaches of it.
    const Market& market() const;
    const Market::Post& post(Cell station) const;

    // Lets the buildings and these stations trade for a month.
    void trade(std::vector<StationMonth>& stations);
    const HandOuts& went() const { return went_; }  // last month
    const StockSources& sources() const { return sources_; }

    // Lets the buildings around a station take so much of a good at once, and tells for which needs they
    // did: the nearest first, each up to what it still wants this month.
    Amounts<Need> hand_out(Cell station, Good good, double amount);
    // How much of each load they would take, one after another, taking none.
    std::vector<double> would_take(Cell station, const std::vector<Load>& cargo);

    // The buildings of some cells, given in order, apart from all others, with ports as they would trade: to
    // try a month's trade on.
    Market apart(const std::vector<Cell>& cells, const Ports& ports) const;

    // What the buildings a station hands goods out to need in a month, only the homes or all of them,
    // and what of it those around them handed out last month.
    Needs needed(const Market::Post& post, bool homes) const { return needed(market_, post, homes); }
    static Needs needed(const Market& market, const Market::Post& post, bool homes);
    Needs from_around(const Market::Post& post) const;
    // The passengers and mail they send, and want, in a month.
    std::array<Load, 2> travellers(const Market::Post& post, bool homes) const;
    // The most of each good the buildings it gathers from could make last month.
    Goods most_made(const Market::Post& post) const;

private:
    // What went to buildings between two months, from which station and for what.
    struct Handed {
        Need need{};
        Good good{};
        int from = 0, to = 0;
        double amount = 0.0;
    };
    // A cell near a station and what its buildings still want: all of it, what they must have, and what
    // the player's own must.
    struct Near {
        int buyer = 0, away = 0;
        double all = 0.0, must = 0.0, mine = 0.0;
        double got = 0.0;
    };

    void refresh(bool new_month) const;
    // Finds what the cells near a station want of a need, less what each `had` of it already.
    void look_round(const Market::Post& post, Need need, const std::vector<double>* had);
    // Shares so much out among them; how much of it went.
    double share_out(double amount);

    const Game& game_;
    const Kinds& kinds_;
    const Ports& ports_;
    const Owners& owners_;
    mutable Market market_;
    mutable int shares_ = -1;  // the version of the player's shares the groups have
    std::vector<Handed> handed_;
    StockSources sources_;
    HandOuts went_;
    std::vector<Near> near_;
};

}  // namespace rail
