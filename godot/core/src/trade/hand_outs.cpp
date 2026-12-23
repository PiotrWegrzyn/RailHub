#include "hand_outs.hpp"

#include <algorithm>
#include <map>
#include <numeric>
#include <string>
#include <tuple>

#include "../tables.hpp"
#include "amounts.hpp"

namespace rail {

namespace {

const std::string WORK = "work";

// Everything of one good together: the cells it left, those it reached and how much of it.
Value by_good(const std::vector<Sent>& sent) {
    struct Lists {
        Ints from, to;
        Floats amounts;
    };
    std::map<std::string, Lists> found;
    for (const Sent& one : sent) {
        Lists& lists = found[one.good ? name_of(*one.good) : WORK];
        lists.from.push_back(one.from);
        lists.to.push_back(one.to);
        lists.amounts.push_back(one.amount);
    }
    Dict value;
    for (auto& [name, lists] : found)
        value.set(name, List{std::move(lists.from), std::move(lists.to), std::move(lists.amounts)});
    return value;
}

std::vector<Sent> from_goods(const Value& read) {
    std::vector<Sent> found;
    for (const auto& [name, lists] : read.dict()) {
        const Ints from = lists[0].ints(), to = lists[1].ints();
        const Floats amounts = lists[2].floats();
        const auto good = name == WORK ? std::nullopt : std::optional(named<Good>(name));
        for (std::size_t i = 0; i < from.size(); ++i) found.push_back({good, from[i], to[i], amounts[i]});
    }
    return found;
}

List as_list(const std::vector<Source>& sources) {
    return listed(sources, [](const Source& one) { return List{name_of(one.need), name_of(one.good), one.from, one.to, one.amount}; });
}

std::vector<Source> sources_from(const Value& read) {
    std::vector<Source> found;
    for (const Value& one : read.list())
        found.push_back({named<Need>(one[0].text()), named<Good>(one[1].text()), static_cast<int>(one[2].integer()),
                         static_cast<int>(one[3].integer()), static_cast<float>(one[4].real())});
    return found;
}

}  // namespace

Value HandOuts::value() const {
    return Dict{{"to_cells", by_good(to_cells)},
                {"to_stations", by_good(to_stations)},
                {"from_stations", by_good(from_stations)},
                {"in_stock", as_list(in_stock)}};
}

HandOuts HandOuts::read(const Value& read) {
    return {from_goods(read["to_cells"]), from_goods(read["to_stations"]), from_goods(read["from_stations"]),
            sources_from(read["in_stock"])};
}

void HandOuts::move(Dict& saved, const Move& move) {
    for (const char* went : {"to_cells", "to_stations", "from_stations"})
        saved[went].dict().each([&](Value& lists) {
            for (const std::size_t end : {0, 1}) move.flats(lists.list()[end]);
        });
    move_sources(saved["in_stock"], move);
}

void move_sources(Value& saved, const Move& move) {
    for (Value& one : saved.list())
        for (const std::size_t end : {2, 3}) one.list()[end] = move.flat(static_cast<int>(one[end].integer()));
}

void StockSources::after_month(std::vector<Source> came, const std::function<double(int, Need)>& held) {
    static const double CRUMB = table("stock_sources", "CRUMB").real();
    came.insert(came.end(), sources_.begin(), sources_.end());
    std::erase_if(came, [&](const Source& one) { return held(one.to, one.need) <= EPSILON; });

    // What came from one place more than once is one source, as if all of it came when it last did.
    const auto place = [&](std::size_t at) {
        const Source& one = came[at];
        return std::tuple(one.need, one.to, one.good, one.from);
    };
    std::vector<std::size_t> order(came.size());
    std::iota(order.begin(), order.end(), 0);
    std::ranges::stable_sort(order, {}, place);
    struct Joined {
        std::size_t last;
        double amount;
    };
    std::vector<Joined> joined;
    for (std::size_t i = 0; i < order.size(); ++i) {
        if (i == 0 || place(order[i]) != place(order[i - 1])) joined.push_back({order[i], 0.0});
        joined.back().amount += came[order[i]].amount;
    }
    std::ranges::sort(joined, {}, [&](const Joined& one) { return std::tuple(came[one.last].need, came[one.last].to, one.last); });

    sources_.clear();
    double since = 0.0;
    for (std::size_t i = 0; i < joined.size(); ++i) {
        Source source = came[joined[i].last];
        if (i == 0 || came[joined[i - 1].last].need != source.need || came[joined[i - 1].last].to != source.to) since = 0.0;
        const double whole = held(source.to, source.need);
        source.amount = static_cast<float>(std::min(joined[i].amount, whole - since));
        since += joined[i].amount;
        if (source.amount > CRUMB * whole) sources_.push_back(source);
    }
}

Value StockSources::value() const { return as_list(sources_); }

void StockSources::load(const Value& read) { sources_ = sources_from(read); }

}  // namespace rail
