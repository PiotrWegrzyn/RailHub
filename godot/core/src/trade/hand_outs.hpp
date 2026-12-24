// Where goods went in a month, and where what works hold in stock came from: a works may live for months
// on what one train brought, and all that while it is known where it came from (railroads.sim.trade,
// stock_sources).
#pragma once

#include <functional>
#include <optional>
#include <vector>

#include "../money/by.hpp"
#include "../regrid.hpp"

namespace rail {

// So much of a good, or of work where there is none, that went from one cell to another. Cells are by
// their number on the map.
struct Sent {
    std::optional<Good> good;
    int from = 0, to = 0;
    float amount = 0.0f;
};

// The same of what works keep in stock, and for which need.
struct Source {
    Need need{};
    Good good{};
    int from = 0, to = 0;
    float amount = 0.0f;
};

// Works use up what came first first, so what is left in stock is what came last.
class StockSources {
public:
    // After a month in which all this came to works, the last first; `held` is what those in a cell
    // have left of a need.
    void after_month(std::vector<Source> came, const std::function<double(int cell, Need need)>& held);

    const std::vector<Source>& all() const { return sources_; }
    Value value() const;
    void load(const Value& read);

private:
    std::vector<Source> sources_;  // for each cell and need those it came from last first
};

void move_sources(Value& saved, const Move& move);  // what StockSources::value gave onto a bigger map

struct HandOuts {
    std::vector<Sent> to_cells, to_stations, from_stations;
    std::vector<Source> in_stock;  // what works held as the month began

    Value value() const;
    static HandOuts read(const Value& read);
    static void move(Dict& saved, const Move& move);  // what value() gave onto a bigger map
};

}  // namespace rail
