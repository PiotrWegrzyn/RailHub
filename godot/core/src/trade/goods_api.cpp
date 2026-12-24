// Where goods are made and where they are wanted, from the last month's trade (railroads.sim.goods_map).
// Buildings want needs, not goods: a good's buyers are the buildings with a need it meets, whichever good
// would fill it.
#include <algorithm>
#include <functional>
#include <map>
#include <optional>
#include <string>

#include "../money/goods.hpp"
#include "trade.hpp"

namespace rail {

namespace {

// Of a good, in a cell or on the whole map.
struct Amount {
    double made = 0.0, left = 0.0, wanted = 0.0, lacking = 0.0;

    void count(const Make& make) {
        made += make.offered;
        left += make.left();
    }
    void count(const Want& want) {
        wanted += want.wanted;
        lacking += want.lacked();
    }
    void count(const Amount& more) {
        made += more.made;
        left += more.left;
        wanted += more.wanted;
        lacking += more.lacking;
    }
};

// The buildings of a kind in a cell with so much of a good, and the need they want it for.
struct Spot {
    const Group* group;
    double amount;
    std::optional<Need> need;
};

List first_of(std::vector<Spot> spots) {
    constexpr std::size_t LISTED = 5;
    std::erase_if(spots, [](const Spot& one) { return one.amount <= 0; });
    std::ranges::stable_sort(spots, std::greater{}, &Spot::amount);
    if (spots.size() > LISTED) spots.resize(LISTED);
    return listed(spots, [](const Spot& one) {
        return Dict{{"cell", one.group->cell},
                    {"kind", name_of(one.group->kind)},
                    {"need", one.need ? Value(name_of(*one.need)) : Value()},
                    {"amount", one.amount}};
    });
}

bool met_by(Need need, Good good) { return std::ranges::find(fits(need), good) != fits(need).end(); }

// Calls told(group, make) for everything made of a good last month, and told(group, want) for everything
// wanted for a need.
template <class Told>
void go_through(const Market& market, Good good, Told told) {
    for (const int i : market.makers[good])
        if (const Group& group = market.groups[market.makes[i].group]; group.traded) told(group, market.makes[i]);
}
template <class Told>
void go_through(const Market& market, Need need, Told told) {
    for (const int i : market.takers[need])
        if (const Group& group = market.groups[market.wants[i].group]; group.traded && market.wants[i].asks) told(group, market.wants[i]);
}

}  // namespace

void Trade::enter_goods(Api& api) {
    api.question("goods_map", [this](const Args&) -> Value {
        const Market& market = economy_.market();
        By<Need, std::optional<Amount>> needs;
        std::map<std::string, Amount> found;
        for (const Need need : all_of<Need>())
            go_through(market, need, [&](const Group&, const Want& want) {
                if (!needs[need]) needs[need].emplace();
                needs[need]->count(want);
            });
        for (const Good good : all_of<Good>()) {
            go_through(market, good, [&](const Group&, const Make& make) { found[name_of(good)].count(make); });
            for (const Need need : all_of<Need>())
                if (needs[need] && met_by(need, good)) found[name_of(good)].count(*needs[need]);
        }
        return listed(found, [](const auto& one) {
            const auto& [name, all] = one;
            return Dict{{"good", name}, {"made", all.made}, {"left", all.left}, {"wanted", all.wanted}, {"short", all.lacking}};
        });
    });
    api.question("good_map", [this](const Args& args) -> Value {
        const Market& market = economy_.market();
        const auto good = named<Good>(args.text("good"));
        std::vector<Spot> made, left, wanted, lacking;
        std::map<Cell, Amount> cells;
        go_through(market, good, [&](const Group& group, const Make& make) {
            cells[group.cell].count(make);
            made.push_back({&group, make.offered, std::nullopt});
            left.push_back({&group, make.left(), std::nullopt});
        });
        for (const Need need : all_of<Need>())
            if (met_by(need, good))
                go_through(market, need, [&](const Group& group, const Want& want) {
                    cells[group.cell].count(want);
                    wanted.push_back({&group, want.wanted, need});
                    lacking.push_back({&group, want.lacked(), need});
                });
        std::erase_if(cells, [](const auto& one) { return one.second.made <= 0 && one.second.wanted <= 0; });
        Dict tops, all = {{"most_made", first_of(std::move(made))},
                          {"most_left", first_of(std::move(left))},
                          {"most_wanted", first_of(std::move(wanted))},
                          {"most_short", first_of(std::move(lacking))},
                          {"tops", nullptr},
                          {"cells", listed(cells, [](const auto& one) { return one.first; })}};
        for (const auto& [name, of] : {std::pair("made", &Amount::made), std::pair("left", &Amount::left),
                                       std::pair("wanted", &Amount::wanted), std::pair("short", &Amount::lacking)}) {
            Floats each;
            double most = 0.0;
            for (const auto& [cell, amount] : cells) {
                each.push_back(static_cast<float>(amount.*of));
                most = std::max(most, amount.*of);
            }
            tops.set(name, most);
            all.set(name, std::move(each));
        }
        all.set("tops", std::move(tops));
        return all;
    });
    api.question("good_in_cell", [this](const Args& args) -> Value {
        const Market& market = economy_.market();
        const auto good = named<Good>(args.text("good"));
        const Slice here = market.groups_at(args.cell("cell"));
        List makers, buyers;
        Amounts<Need> got, nearby;
        for (int g = here.first; g < here.last; ++g) {
            const Group& group = market.groups[g];
            if (!group.traded) continue;
            if (const Make* make = market.make_of(group, good); make != nullptr && make->offered > 0)
                makers.push_back(Dict{{"kind", name_of(group.kind)},
                                      {"made", make->offered},
                                      {"left", make->left()}});
            for (int i = group.wants.first; i < group.wants.last; ++i) {
                const Want& want = market.wants[i];
                if (!want.asks || want.wanted <= 0 || !met_by(want.need, good)) continue;
                buyers.push_back(Dict{{"kind", name_of(group.kind)},
                                      {"need", name_of(want.need)},
                                      {"wanted", want.wanted},
                                      {"got", want.got}});
                const auto known = std::ranges::find(got, want.need, &std::pair<Need, double>::first);
                if (known == got.end()) {
                    got.emplace_back(want.need, want.got);
                    nearby.emplace_back(want.need, want.local);
                } else {
                    known->second += want.got;
                    nearby[static_cast<std::size_t>(known - got.begin())].second += want.local;
                }
            }
        }
        List around;
        for (std::size_t i = 0; i < got.size(); ++i)
            around.push_back(Dict{{"need", name_of(got[i].first)}, {"got", got[i].second}, {"nearby", nearby[i].second}});
        return Dict{{"makers", std::move(makers)}, {"buyers", std::move(buyers)}, {"nearby", std::move(around)}};
    });
}

}  // namespace rail
