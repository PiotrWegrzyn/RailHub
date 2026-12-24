#include "market.hpp"

#include <algorithm>
#include <span>
#include <utility>

#include "../tables.hpp"
#include "points.hpp"

namespace rail {

namespace {

// Where each kind stands among those sharing a cell: as the tables list who makes, who needs and ports.
int order_of(BuildingKind kind) {
    static const auto ORDER = [] {
        By<BuildingKind, int> found(-1);
        int next = 0;
        const auto put = [&](BuildingKind one) {
            if (found[one] < 0) found[one] = next++;
        };
        for (const char* constant : {"MAKES", "NEEDS"})
            for (const auto& [name, amounts] : table("goods", constant).dict()) put(named<BuildingKind>(name));
        for (const BuildingKind one : names_in<BuildingKind>(table("constructions", "PORT_KINDS"))) put(one);
        return found;
    }();
    return ORDER[kind];
}

template <class List, class Key, class Of>
auto& found_or_added(List& list, std::size_t from, Key key, Of of) {
    for (std::size_t at = from; at < list.size(); ++at)
        if (list[at].*of == key) return list[at];
    auto& added = list.emplace_back();
    added.*of = key;
    return added;
}

int size_of(const auto& list) { return static_cast<int>(list.size()); }

}  // namespace

bool trades(BuildingKind kind) { return order_of(kind) >= 0; }

const std::vector<Need>& meets(Good good) {
    static const By<Good, std::vector<Need>> MEETS(table("station_trade", "MEETS"), {}, names_in<Need>);
    return MEETS[good];
}

bool is_by_wire(Need need) {
    static const auto BY_WIRE = [] {
        By<Need, bool> found(false);
        for (const Need one : names_in<Need>(table("station_trade", "BY_WIRE"))) found[one] = true;
        return found;
    }();
    return BY_WIRE[need];
}

Market::Market(const Land& land)
    : land_(land),
      rim_(static_cast<int>(table("reach", "WIRED_REACH").integer())),
      width_(land.grid().cols() + 2 * rim_) {
    for (int odd = 0; odd < 2; ++odd) {
        starts_ = {0};
        for (const Near& one : land.grid().steps_around(odd == 1, rim_)) {
            std::vector<int>& steps = steps_[static_cast<std::size_t>(odd)];
            if (one.away >= size_of(starts_)) starts_.push_back(size_of(steps));
            steps.push_back(one.cell.row * width_ + one.cell.col);
        }
        starts_.push_back(size_of(steps_[static_cast<std::size_t>(odd)]));
    }
}

const Market::Pattern& Market::pattern(BuildingKind kind, const Kinds& kinds) {
    std::optional<Pattern>& found = patterns_[kind];
    if (found) return *found;
    found.emplace();
    const KindYear& rules = kinds.of(kind, year_);
    const auto want = [&](Need need) -> Want& { return found_or_added(found->wants, 0, need, &Want::need); };
    const auto make = [&](Good good) -> Make& { return found_or_added(found->makes, 0, good, &Make::good); };
    for (const auto& [need, amount] : rules.needs) {
        Want& one = want(need);
        one.month = amount;
        one.bonus = amount_of(rules.parts, need);
    }
    for (const auto& [need, most] : rules.stock) {
        Want& one = want(need);
        one.stocked = true;
        one.most = most;
    }
    for (const Need need : rules.asks) want(need).asks = true;
    for (const auto& [good, amount] : rules.makes) make(good).most = amount;
    if (rules.making) {
        make(rules.making->line.makes);
        for (const auto& [good, amount] : rules.making->also) make(good);
        if (rules.making->other) make(rules.making->other->makes).other = true;
    }
    return *found;
}

bool Market::lay_out(const Constructions& built, const Kinds& kinds, const Ports& ports, int year, bool new_month) {
    const bool as_it_was = version_ == built.version() && year_ == year;
    if (as_it_was && (!new_month || (!any_gone_ && turn_ports(kinds, ports)))) return false;
    if (year_ != year) patterns_ = {};
    version_ = built.version();
    year_ = year;
    lay_out_after({std::move(groups), std::move(wants), std::move(makes)}, built, kinds, ports, !new_month);
    return true;
}

void Market::lay_out_again(const Constructions& built, const Kinds& kinds, const Ports& ports, int year,
                           const std::vector<Had>& had) {
    version_ = built.version();
    year_ = year;
    Rows before;
    for (const Had& one : had) {
        Group& group = before.groups.emplace_back();
        group.kind = one.kind;
        group.cell = one.cell;
        group.wants = {size_of(before.wants), size_of(before.wants) + size_of(one.needs)};
        group.makes = {size_of(before.makes), size_of(before.makes) + size_of(one.goods)};
        for (const Need need : one.needs) before.wants.emplace_back().need = need;
        for (const Good good : one.goods) before.makes.emplace_back().good = good;
    }
    lay_out_after(before, built, kinds, ports, true);
}

void Market::clear() {
    groups.clear();
    wants.clear();
    makes.clear();
    for (const Need need : all_of<Need>()) {
        takers[need].clear();
        buyers[need].clear();
    }
    for (const Good good : all_of<Good>()) {
        makers[good].clear();
        sellers[good].clear();
    }
    for (const BuildingKind kind : all_of<BuildingKind>()) of_kind[kind].clear();
    posts_.clear();
    first_on_.assign(static_cast<std::size_t>(spots()), -1);
    any_gone_ = false;
}

void Market::lay_out_after(const Rows& before, const Constructions& built, const Kinds& kinds, const Ports& ports, bool keep_gone) {
    clear();
    groups.reserve(before.groups.size());
    wants.reserve(before.wants.size());
    makes.reserve(before.makes.size());
    const Grid& grid = land_.grid();
    Slice were;
    for (int flat = 0; flat < grid.count(); ++flat) {
        const Cell cell = grid.cell(flat);
        while (were.last < size_of(before.groups) && before.groups[were.last].cell == cell) ++were.last;
        add_all(cell, built, kinds, ports, before, keep_gone ? were : Slice());
        were.first = were.last;
    }
    keep_from(before);
    hold_back_new();
}

void Market::hold_back_new() {
    By<BuildingKind, bool> knows(false);  // whether any of a kind traded last month
    for (const Group& group : groups) knows[group.kind] |= group.traded;
    for (std::size_t first = 0, last = 0; first < groups.size(); first = last) {
        bool traded = false;
        while (last < groups.size() && groups[last].spot == groups[first].spot) traded |= groups[last++].traded;
        for (std::size_t g = first; g < last; ++g)
            for (int i = groups[g].wants.first; !groups[g].traded && i < groups[g].wants.last; ++i)
                wants[i].wanted = traded && knows[groups[g].kind] ? 0.0 : Want().wanted;
    }
}

Market Market::apart(const std::vector<Cell>& cells, const Constructions& built, const Kinds& kinds, const Ports& ports) const {
    Market found(land_);
    found.version_ = version_;
    found.year_ = year_;
    found.patterns_ = patterns_;
    found.first_on_.assign(static_cast<std::size_t>(spots()), -1);
    for (const Cell cell : cells) found.add_all(cell, built, kinds, ports);
    found.keep_from(*this);
    return found;
}

void Market::add_all(Cell cell, const Constructions& built, const Kinds& kinds, const Ports& ports, const Rows& before, Slice were) {
    std::vector<std::pair<BuildingKind, int>> here;
    for (const Construction& one : built.at(cell)) {
        const auto* building = std::get_if<Building>(&one);
        if (building == nullptr) continue;
        const auto same = std::ranges::find(here, building->kind, &std::pair<BuildingKind, int>::first);
        if (same != here.end()) ++same->second;
        else here.emplace_back(building->kind, 1);
    }
    std::map<BuildingKind, const Group*> had;  // of what is gone and of ports, as another may stand there now
    for (int g = were.first; g < were.last; ++g) {
        const Group& was = before.groups[g];
        const bool gone = std::ranges::find(here, was.kind, &std::pair<BuildingKind, int>::first) == here.end();
        if (gone) here.emplace_back(was.kind, 0);
        if (gone || is_port(was.kind)) had[was.kind] = &was;
        any_gone_ |= gone;
    }
    std::ranges::sort(here, {}, [](const auto& one) { return order_of(one.first); });
    for (const auto& [kind, count] : here) add(kind, cell, count, kinds, ports, before, had.contains(kind) ? had[kind] : nullptr);
}

void Market::add(BuildingKind kind, Cell cell, int count, const Kinds& kinds, const Ports& ports, const Rows& before, const Group* had) {
    const int at = size_of(groups);
    Group& group = groups.emplace_back();
    group.kind = kind;
    group.cell = cell;
    group.spot = spot(cell);
    group.count = count;
    group.rules = &kinds.of(kind, year_);
    fill(group, kinds, ports, wants, makes);
    if (had != nullptr) {  // a port took and gave what no other of its kind does
        for (int i = had->wants.first; i < had->wants.last; ++i)
            found_or_added(wants, static_cast<std::size_t>(group.wants.first), before.wants[i].need, &Want::need).asks |= is_port(kind);
        for (int i = had->makes.first; i < had->makes.last; ++i)
            found_or_added(makes, static_cast<std::size_t>(group.makes.first), before.makes[i].good, &Make::good);
        group.wants.last = size_of(wants);
        group.makes.last = size_of(makes);
    }
    for (int i = group.wants.first; i < group.wants.last; ++i) wants[i].group = at;
    for (int i = group.makes.first; i < group.makes.last; ++i) makes[i].group = at;
    if (first_on_[group.spot] < 0) first_on_[group.spot] = at;
    of_kind[kind].push_back(at);
    list(group);
}

void Market::fill(Group& group, const Kinds& kinds, const Ports& ports, std::vector<Want>& taken, std::vector<Make>& made) {
    group.wants.first = size_of(taken);
    group.makes.first = size_of(made);
    const Pattern& each = pattern(group.kind, kinds);
    for (Want want : each.wants) {
        want.month *= group.count;
        want.most *= group.count;
        want.bonus *= group.count;
        taken.push_back(want);
    }
    for (Make make : each.makes) {
        make.most *= group.count;
        made.push_back(make);
    }
    if (is_port(group.kind)) {
        const auto want = [&](Need need) -> Want& {
            Want& found = found_or_added(taken, static_cast<std::size_t>(group.wants.first), need, &Want::need);
            found.asks = true;
            return found;
        };
        static const Port::Trading NOTHING;
        const Port* port = ports.at(group.cell);
        const Port::Trading& month = port == nullptr ? NOTHING : port->month;
        for (const auto& [need, amount] : month.takes) want(need).month += group.count * amount;
        for (const auto& [need, amount] : month.stores) want(need).more += group.count * amount;
        for (const auto& [good, amount] : month.gives)
            found_or_added(made, static_cast<std::size_t>(group.makes.first), good, &Make::good).most = group.count * amount;
    }
    group.wants.last = size_of(taken);
    group.makes.last = size_of(made);
}

bool Market::turn_ports(const Kinds& kinds, const Ports& ports) {
    std::vector<Want> taken;
    std::vector<Make> made;
    for (const auto& [cell, port] : ports.all()) {
        const Group& group = *find(*ports.kind_at(cell), cell);
        Group now = group;
        fill(now, kinds, ports, taken, made);
        const auto taken_now = std::span(taken).subspan(static_cast<std::size_t>(now.wants.first));
        const auto made_now = std::span(made).subspan(static_cast<std::size_t>(now.makes.first));
        const auto taken_before = std::span(wants).subspan(static_cast<std::size_t>(group.wants.first), taken_now.size());
        const auto made_before = std::span(makes).subspan(static_cast<std::size_t>(group.makes.first), made_now.size());
        if (group.wants.last - group.wants.first != size_of(taken_now) || group.makes.last - group.makes.first != size_of(made_now) ||
            !std::ranges::equal(taken_now, taken_before, {}, &Want::need, &Want::need) ||
            !std::ranges::equal(made_now, made_before, {}, &Make::good, &Make::good))
            return false;
        for (std::size_t i = 0; i < taken_now.size(); ++i) {
            taken_before[i].month = taken_now[i].month;
            taken_before[i].more = taken_now[i].more;
        }
        for (std::size_t i = 0; i < made_now.size(); ++i) made_before[i].most = made_now[i].most;
        const Slice here = groups_at(cell);
        for (const Make& make : made_before) {
            double& most = sellers[make.good][make.seller].most;
            most = 0.0;
            for (int g = here.first; g < here.last; ++g)
                if (const Make* one = make_of(groups[g], make.good)) most += one->most;
        }
    }
    return true;
}

// Counts a group's cell among those wanting what it takes and making what it does.
void Market::list(Group& group) {
    for (int i = group.wants.first; i < group.wants.last; ++i) {
        Want& want = wants[i];
        std::vector<Buyer>& known = buyers[want.need];
        std::vector<int>& taking = takers[want.need];
        if (known.empty() || known.back().spot != group.spot) known.push_back({group.spot, {size_of(taking), 0}, false});
        taking.push_back(i);
        known.back().stocks |= want.stocked;
        known.back().takers.last = size_of(taking);
        want.buyer = size_of(known) - 1;
    }
    for (int i = group.makes.first; i < group.makes.last; ++i) {
        Make& make = makes[i];
        std::vector<Seller>& known = sellers[make.good];
        if (known.empty() || known.back().spot != group.spot) known.push_back({group.spot, 0.0, 0.0, 0.0});
        makers[make.good].push_back(i);
        known.back().most += make.most;
        make.seller = size_of(known) - 1;
    }
}

void Market::keep_from(const auto& before) {
    std::size_t next = 0;
    for (Group& group : groups) {
        while (next < before.groups.size() && before.groups[next].cell < group.cell) ++next;
        std::size_t at = next;
        while (at < before.groups.size() && before.groups[at].cell == group.cell && before.groups[at].kind != group.kind) ++at;
        if (at == before.groups.size() || before.groups[at].cell != group.cell) continue;
        const Group& was = before.groups[at];
        group.traded = was.traded;
        group.wanted = was.wanted;
        group.satisfaction = was.satisfaction;
        group.owned = was.owned;
        group.first = was.first;
        group.reserved = was.reserved;
        for (int i = group.wants.first; was.traded && i < group.wants.last; ++i) wants[i].wanted = 0.0;
        for (int i = was.wants.first; i < was.wants.last; ++i)
            if (Want* want = want_of(group, before.wants[i].need)) {
                const Want& had = before.wants[i];
                want->stock = had.stock;
                want->taken = had.taken;
                want->got = had.got;
                want->wanted = had.wanted;
                want->local = had.local;
            }
        for (int i = was.makes.first; i < was.makes.last; ++i)
            if (Make* make = make_of(group, before.makes[i].good)) {
                make->could = before.makes[i].could;
                make->offered = before.makes[i].offered;
                make->given = before.makes[i].given;
                make->sent = before.makes[i].sent;
            }
    }
}

Slice Market::groups_on(int spot) const {
    const int first = first_on_.empty() ? -1 : first_on_[spot];
    if (first < 0) return {};
    int last = first;
    while (last < size_of(groups) && groups[last].spot == spot) ++last;
    return {first, last};
}

Group* Market::find(BuildingKind kind, Cell cell) {
    const Slice here = groups_at(cell);
    for (int at = here.first; at < here.last; ++at)
        if (groups[at].kind == kind) return &groups[at];
    return nullptr;
}

Want* Market::want_of(const Group& group, Need need) {
    for (int i = group.wants.first; i < group.wants.last; ++i)
        if (wants[i].need == need) return &wants[i];
    return nullptr;
}

Make* Market::make_of(const Group& group, Good good) {
    for (int i = group.makes.first; i < group.makes.last; ++i)
        if (makes[i].good == good) return &makes[i];
    return nullptr;
}

bool Market::takes(const Group& group, std::optional<Good> good) const {
    for (int i = group.wants.first; i < group.wants.last; ++i) {
        const Want& want = wants[i];
        if (want.asks && (good ? std::ranges::find(meets(*good), want.need) != meets(*good).end() : want.need == Need::WORK))
            return true;
    }
    return false;
}

bool Market::gives(const Group& group, std::optional<Good> good) const {
    if (!good) return work_made(group.kind) > 0;
    const Make* make = make_of(group, *good);
    return make != nullptr && (make->most > 0 || make->offered > 0);
}

void Market::weigh(Group& group) {
    const Recipe* recipe = recipe_of(group.kind);
    double gave = 0.0, could_make = 0.0;
    for (int i = group.makes.first; i < group.makes.last; ++i) {
        const Make& make = makes[i];
        if (make.other) {
            gave += make.given * recipe->most / recipe->other->most;
        } else {
            gave += make.given;
            could_make += make.could;
        }
    }
    if (is_miracle(group.kind)) gave = could_make;
    Amounts<Need> more;
    for (int i = group.wants.first; i < group.wants.last; ++i) {
        const Want& want = wants[i];
        got_[want.need] = want.got;
        if (!is_port(group.kind)) continue;
        const double extra = want.month / group.count - amount_of(group.rules->needs, want.need);
        if (extra > 0) more.emplace_back(want.need, extra);
    }
    const Fed fed = fed_by(*group.rules, group.kind, group.count, got_, more);
    for (int i = group.wants.first; i < group.wants.last; ++i) got_[wants[i].need] = 0.0;
    group.wanted = fed.needed + could_make;
    group.satisfaction.reset();
    if (group.wanted > 0) group.satisfaction = satisfaction_of(fed, gave, could_make);
}

const Market::Post& Market::post(Cell station, Reach reach, const Constructions& built) {
    const auto [at, fresh] = posts_.try_emplace(station);
    Post& post = at->second;
    if (!fresh && post.reach.delivery == reach.delivery && post.reach.collection == reach.collection) return post;
    post = {};
    post.reach = reach;
    const auto add = [](std::vector<Reached>& reached, int place, int away) {
        if (reached.empty() || reached.back().place != place) reached.push_back({place, away});
    };
    const std::vector<Cell> cells = built.station_cells(station);
    for (const Near& near : land_.grid().within_any(cells, reach.delivery)) {
        const Slice here = groups_at(near.cell);
        for (int g = here.first; g < here.last; ++g) {
            post.groups.push_back(g);
            for (int i = groups[g].wants.first; i < groups[g].wants.last; ++i)
                add(post.near[wants[i].need], wants[i].buyer, near.away);
        }
    }
    std::ranges::stable_sort(post.groups, {}, [&](int g) { return place_of(groups[g].kind); });
    for (const Near& near : land_.grid().within_any(cells, reach.collection)) {
        const Slice here = groups_at(near.cell);
        for (int g = here.first; g < here.last; ++g)
            for (int i = groups[g].makes.first; i < groups[g].makes.last; ++i)
                add(post.far[makes[i].good], makes[i].seller, near.away);
    }
    return post;
}

}  // namespace rail
