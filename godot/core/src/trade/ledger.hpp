// What the buildings of each kind in each cell took in money, month by month, and how satisfied they
// were (railroads.sim.ledger): this year so far, last year and each of the last quarter's months.
#pragma once

#include <optional>
#include <utility>
#include <vector>

#include "../value.hpp"
#include "../names.gen.hpp"

namespace rail {

struct Takings {
    double output = 0.0;   // what all of them sold of what they made, at its market price
    double sold = 0.0;     // of the player's share of them, what went into the player's stations
    double freight = 0.0;  // and about what carrying that on earns

    double yours() const { return sold + freight; }
    bool any() const { return output != 0.0 || sold != 0.0 || freight != 0.0; }
    void add(const Takings& more, double times = 1.0);
};

class Ledger {
public:
    void load(const Value& read);
    Value value() const;

    using Place = std::pair<BuildingKind, Cell>;
    struct Month {
        Takings taken;
        std::optional<double> satisfaction;  // nothing where they did not trade
    };
    // Counts a month of trade, so many months from the start, into the books; the places in their order.
    void record(const std::vector<std::pair<Place, Month>>& trade, int month);

    // Nothing if trade did not run through all of last year.
    std::optional<Takings> last_year(Place place) const;
    Takings this_year(Place place) const;
    // Over the next year at the pace of the last quarter; nothing before any trade.
    std::optional<Takings> forecast(Place place) const;
    // Over the last quarter, on average over the months they traded; full before they traded.
    double satisfaction(Place place) const;

private:
    struct Books {
        Takings year, last;
        std::vector<Month> recent;  // the latest last, as many as the quarter has
        bool empty() const;
    };
    const Books* find(Place place) const;

    std::vector<std::pair<Place, Books>> books_;  // in the order of the places
    std::optional<int> year_;  // counted from the start, the books are open for
    int months_ = 0, last_months_ = 0, recent_months_ = 0;
};

}  // namespace rail
