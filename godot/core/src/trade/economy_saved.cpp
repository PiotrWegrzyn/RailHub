// The economy as a start and a save keep it: for each kind of building the cells it stands in, and in
// the same order what its buildings there hold, got and made. What goes back into rules is kept to the
// last digit, what is only shown as rounded numbers.
#include <algorithm>
#include <cmath>
#include <functional>
#include <map>

#include "../building/building.hpp"
#include "economy.hpp"

namespace rail {

namespace {

// A number for each of some groups, under the name of a need or a good; nothing where all are 0.
template <class Numbers>
void put(Dict& into, const std::string& name, Numbers numbers) {
    const auto is_zero = [](const auto& one) {
        if constexpr (std::is_same_v<Numbers, List>) return one.real() == 0.0;
        else return one == 0.0f;
    };
    if (!std::ranges::all_of(numbers, is_zero)) into.set(name, std::move(numbers));
}

// What is gone from the map since the last month and the ports, by cell, with what each got and made there.
std::vector<Market::Had> had_from(const Value& read, const Grid& grid) {
    std::vector<Market::Had> found;
    for (const auto& [name, kept] : read["kinds"].dict()) {
        const auto kind = named<BuildingKind>(name);
        const Ints cells = kept["cells"].ints();
        for (const int flat : is_port(kind) ? cells : kept["gone"].ints()) {
            const auto at = std::ranges::find(cells, flat) - cells.begin();
            Market::Had& one = found.emplace_back(Market::Had{grid.cell(flat), kind, {}, {}});
            const auto put_in = [&](auto& list, const char* column) {
                using One = std::ranges::range_value_t<decltype(list)>;
                for (const auto& [thing, amounts] : kept[column].dict())
                    if (amounts.floats()[static_cast<std::size_t>(at)] != 0.0f && std::ranges::find(list, named<One>(thing)) == list.end())
                        list.push_back(named<One>(thing));
            };
            for (const char* column : {"wanted_more", "got"}) put_in(one.needs, column);
            for (const char* column : {"could_more", "offered", "given"}) put_in(one.goods, column);
        }
    }
    std::ranges::sort(found, {}, [](const Market::Had& one) { return std::pair(one.cell, one.kind); });
    return found;
}

}  // namespace

Value Economy::value(const Kinds& rules) const {
    refresh(false);
    const int year = game_.module<Boards>().year();
    std::map<BuildingKind, std::vector<int>> by_kind;
    for (std::size_t g = 0; g < market_.groups.size(); ++g) by_kind[market_.groups[g].kind].push_back(static_cast<int>(g));
    Dict kinds;
    for (const auto& [kind, groups] : by_kind) {
        std::vector<Need> needs;
        std::vector<Good> goods;
        Ints cells, fresh, gone;
        for (const int g : groups) {
            const Group& group = market_.groups[g];
            cells.push_back(game_.land.grid().flat(group.cell));
            if (!group.traded) fresh.push_back(cells.back());
            if (group.count == 0) gone.push_back(cells.back());
            for (int i = group.wants.first; i < group.wants.last; ++i)
                if (std::ranges::find(needs, market_.wants[i].need) == needs.end()) needs.push_back(market_.wants[i].need);
            for (int i = group.makes.first; i < group.makes.last; ++i)
                if (std::ranges::find(goods, market_.makes[i].good) == goods.end()) goods.push_back(market_.makes[i].good);
        }
        const auto of_needs = [&](const std::function<double(const Group&, const Want&)>& of, bool to_the_last_digit) {
            Dict found;
            for (const Need need : needs) {
                List exact;
                Floats rounded;
                for (const int g : groups) {
                    const Want* want = market_.want_of(market_.groups[g], need);
                    const double amount = want == nullptr ? 0.0 : of(market_.groups[g], *want);
                    if (to_the_last_digit) exact.push_back(amount);
                    else rounded.push_back(static_cast<float>(amount));
                }
                if (to_the_last_digit) put(found, name_of(need), std::move(exact));
                else put(found, name_of(need), std::move(rounded));
            }
            return found;
        };
        const auto of_goods = [&](const auto& of) {
            Dict found;
            for (const Good good : goods) {
                Floats rounded;
                for (const int g : groups) {
                    const Make* make = market_.make_of(market_.groups[g], good);
                    rounded.push_back(make == nullptr ? 0.0f : static_cast<float>(of(market_.groups[g], *make)));
                }
                put(found, name_of(good), std::move(rounded));
            }
            return found;
        };
        Floats wanted, satisfied;
        for (const int g : groups) {
            wanted.push_back(static_cast<float>(market_.groups[g].wanted));
            satisfied.push_back(static_cast<float>(market_.groups[g].satisfaction.value_or(0.0)));
        }
        kinds.set(name_of(kind),
                  Dict{{"cells", std::move(cells)},
                       {"fresh", std::move(fresh)},
                       {"gone", std::move(gone)},
                       {"stock", of_needs([](const Group&, const Want& want) { return want.stock; }, true)},
                       {"taken", of_needs([](const Group&, const Want& want) { return want.taken; }, true)},
                       {"local", of_needs([](const Group&, const Want& want) { return want.local; }, true)},
                       // What they wanted, and could make, is told only where it is not the same now.
                       {"wanted_more", of_needs([&](const Group& group, const Want& want) {
                            if (!group.traded || !want.asks) return 0.0;
                            const double by_rules =
                                amount_of(rules.of(group.kind, year).needs, want.need) - amount_of(group.rules->needs, want.need);
                            return want.wanted - (want.month + want.more + group.count * by_rules);
                        }, true)},
                       {"got", of_needs([](const Group&, const Want& want) { return want.got; }, false)},
                       {"could_more", of_goods([](const Group& group, const Make& make) {
                            return group.traded ? make.could - make.most : 0.0;
                        })},
                       {"offered", of_goods([](const Group&, const Make& make) { return make.offered; })},
                       {"given", of_goods([](const Group&, const Make& make) { return make.given; })},
                       {"wanted", std::move(wanted)},
                       {"satisfied", std::move(satisfied)}});
    }
    return Dict{{"kinds", std::move(kinds)},
                {"handed", listed(handed_, [](const Handed& one) {
                     return List{name_of(one.need), name_of(one.good), one.from, one.to, one.amount};
                 })},
                {"sources", sources_.value()},
                {"went", went_.value()}};
}

void Economy::move(Dict& saved, const Move& move) {
    saved["kinds"].dict().each([&](Value& kept) {
        for (const char* cells : {"cells", "fresh", "gone"}) move.flats(kept.dict()[cells]);
    });
    for (Value& one : saved["handed"].list())
        for (const std::size_t end : {2, 3}) one.list()[end] = move.flat(static_cast<int>(one[end].integer()));
    move_sources(saved["sources"], move);
    HandOuts::move(saved["went"].dict(), move);
}

void Economy::load(const Value& read) {
    const Grid& grid = game_.land.grid();
    market_.lay_out_again(game_.built, kinds_, ports_, game_.module<Boards>().year(), had_from(read, grid));
    for (const auto& [name, kept] : read["kinds"].dict()) {
        const auto kind = named<BuildingKind>(name);
        const Ints cells = kept["cells"].ints(), fresh = kept["fresh"].ints();
        std::vector<Group*> groups;
        for (const int flat : cells) {
            groups.push_back(market_.find(kind, grid.cell(flat)));
            if (groups.back() == nullptr) throw Wrong("No " + name + " in cell " + std::to_string(flat));
            groups.back()->traded = std::ranges::find(fresh, flat) == fresh.end();
        }
        const Floats wanted = kept["wanted"].floats(), satisfied = kept["satisfied"].floats();
        for (std::size_t at = 0; at < groups.size(); ++at) {
            Group& group = *groups[at];
            if (!group.traded) continue;
            group.wanted = wanted[at];
            if (group.wanted > 0) group.satisfaction = satisfied[at];
            for (int i = group.wants.first; i < group.wants.last; ++i)
                if (market_.wants[i].asks) market_.wants[i].wanted = market_.wants[i].month + market_.wants[i].more;
            for (int i = group.makes.first; i < group.makes.last; ++i) market_.makes[i].could = market_.makes[i].most;
        }
        const auto each_want = [&](const char* what, const auto& set) {
            for (const auto& [need, amounts] : kept[what].dict())
                for (std::size_t at = 0; at < groups.size(); ++at)
                    if (Want* want = market_.want_of(*groups[at], named<Need>(need))) set(*want, amounts[at].real());
        };
        each_want("stock", [](Want& want, double amount) { want.stock = amount; });
        each_want("taken", [](Want& want, double amount) { want.taken = amount; });
        each_want("local", [](Want& want, double amount) { want.local = amount; });
        each_want("wanted_more", [](Want& want, double amount) { want.wanted += amount; });
        for (const auto& [need, amounts] : kept["got"].dict()) {
            const Floats got = amounts.floats();
            for (std::size_t at = 0; at < groups.size(); ++at)
                if (Want* want = market_.want_of(*groups[at], named<Need>(need))) want->got = got[at];
        }
        const auto each_make = [&](const char* what, double Make::*of) {
            for (const auto& [good, amounts] : kept[what].dict()) {
                const Floats held = amounts.floats();
                for (std::size_t at = 0; at < groups.size(); ++at)
                    if (Make* make = market_.make_of(*groups[at], named<Good>(good))) make->*of += held[at];
            }
        };
        each_make("could_more", &Make::could);
        each_make("offered", &Make::offered);
        each_make("given", &Make::given);
    }
    market_.hold_back_new();
    for (const Value& one : read["handed"].list())
        handed_.push_back({named<Need>(one[0].text()), named<Good>(one[1].text()), static_cast<int>(one[2].integer()),
                           static_cast<int>(one[3].integer()), one[4].real()});
    sources_.load(read["sources"]);
    went_ = HandOuts::read(read["went"]);
}

}  // namespace rail
