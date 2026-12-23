#include "plots.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <set>

#include "../building/lines.hpp"
#include "../sums.hpp"
#include "../tables.hpp"
#include "hexes.hpp"
#include "noise.hpp"

namespace rail::streets {

namespace {

struct Rules {
    Rules() {
        const Value& read = table("streets", "plots");
        apart = read["APART"].real();
        down = read["CELLS_APART"][0].real();
        across = read["CELLS_APART"][1].real();
        middle_reach = read["MIDDLE_REACH"].real();
        middle_sixths = static_cast<std::size_t>(read["MIDDLE_SIXTHS"].integer());
        feet_out = read["FEET_OUT"].real();
        before = read["HIDES"][0].real();
        beside = read["HIDES"][1].real();
        for (const Value& kind : read["PARTED"].list()) parted[static_cast<std::size_t>(filler_of(kind.text()))] = true;
        parted_cells = read["PARTED_CELLS"].real();
        parted_sides = read["PARTED_SIDES"].real();
        fence = table("streets", "garden_fences")["LENGTH"].real() / 2;
        metres = table("streets", "lit_scene")["CELL_METRES"].real();
    }

    // How far apart the numbers lie that things are picked by: of one thing of a cell and the next, and of a cell and
    // the next down the map and across it.
    double apart, down, across;
    double middle_reach;        // how far from its cell's middle what is laid out there reaches, in metres
    std::size_t middle_sixths;  // how many sixths have to lie free side by side for something to be
    double feet_out;            // how far from its cell's middle a building of one sixth stands, in metres
    double before, beside;      // how near before it and beside it something tall hides it
    std::array<bool, FILLERS> parted{};  // the kinds of plots with fences between them
    double parted_cells, parted_sides;   // the share of cells that have some, and of sides in those
    double fence;               // half the length of a piece of fence, in metres
    double metres;              // to a cell, as the layouts are drawn up
};

const Rules& rules() {
    static const Rules found;
    return found;
}

std::size_t of(Filler kind) { return static_cast<std::size_t>(kind); }

// The sixths of a cell with plots on them, parted where something stands between, each stretch in order round
// the cell.
std::vector<std::vector<int>> runs_of(const Sixths& sixths) {
    const auto free = [&](int side) { return is_plot(sixths[static_cast<std::size_t>(side % SIDES)]); };
    std::vector<std::vector<int>> runs;
    if (std::ranges::all_of(sixths, is_plot)) return {{0, 1, 2, 3, 4, 5}};
    for (int side = 0; side < SIDES; ++side) {
        if (!free(side) || free(side + SIDES - 1)) continue;
        std::vector<int> run;
        for (int on = side; free(on); ++on) run.push_back(on % SIDES);
        runs.push_back(std::move(run));
    }
    return runs;
}

// Who or what of all that is on the roads is about on plots in an age, by the name a layout calls them.
std::vector<std::string> walkers(const std::string& name, int age) {
    const Value& read = table("streets", "plot_layouts");
    const Value& roads = table("streets", "kerbside");
    const auto has = [](const Value& list, const std::string& one) {
        return std::ranges::any_of(list.list(), [&](const Value& each) { return each.text() == one; });
    };
    std::vector<std::string> found;
    const auto see = [&](const Value& comes, bool wanted) {
        const std::string& kind = comes["kind"].text();
        const bool here = comes["ages"][0].integer() <= age && age <= comes["ages"][1].integer();
        if (wanted && here && std::ranges::find(found, kind) == found.end()) found.push_back(kind);
    };
    if (const Value* wheels = read["WHEELS_OF"].find(name)) {
        for (const char* list : {"WAITING", "DRIVING"})
            for (const Value& comes : roads[list].list()) see(comes, has(*wheels, comes["kind"].text()));
        return found;
    }
    const Value& folk = read["FOLK_OF"][name];
    for (const Value& comes : roads["WALKING"].list()) {
        const std::string& kind = comes["kind"].text();
        const bool about = std::ranges::any_of(comes["roads"].list(), [&](const Value& road) {
            return std::ranges::any_of(folk["roads"].list(), [&](const Value& one) { return one.integer() == road.integer(); });
        });
        see(comes, about && !has(folk["but"], kind) && (folk["only"].list().empty() || has(folk["only"], kind)));
    }
    return found;
}

}  // namespace

Plots::Plots(int age, double viewer) : age_(age), viewer_(viewer) {
    const double turn = viewer * std::numbers::pi / 180;
    to_viewer_ = {std::cos(turn), std::sin(turn)};
    const Layouts& all = layouts();
    for (int number = 0; number < all.partings; ++number) {
        const Layout& one = all.all[static_cast<std::size_t>(number)];
        auto& into = number < all.fences ? offered_ : fences_;
        for (std::size_t kind = 0; kind < FILLERS; ++kind)
            if (one.often[kind] > 0 && one.in_age(age)) into[kind].emplace_back(number, one.often[kind]);
    }
    for (const Layout& one : all.all) {
        std::vector<Spot>& spots = spots_.emplace_back();
        std::map<std::vector<std::string>, int> alike;
        for (const Put& put : one.puts) {
            const Choice& may = choice(put.what);
            if (may.picks.empty()) continue;
            int& next = alike[put.what];
            const int its = put.like < 0 ? next : put.like;
            next = its + 1;
            spots.push_back({&put, &may, its, std::hypot(put.out, put.across) < rules().middle_reach});
        }
    }
}

// Every look of the things named that belong to this age.
const Plots::Choice& Plots::choice(const std::vector<std::string>& what) {
    const auto [kept, fresh] = choices_.try_emplace(what);
    Choice& found = kept->second;
    if (!fresh) return found;
    for (const std::string& name : what) {
        if (const auto one = things().plots.find(name); one != things().plots.end()) {
            const Thing& thing = one->second;
            found.front = found.front || thing.front;
            found.tall = found.tall || thing.tall;
            if (thing.first_age <= age_ && age_ <= thing.last_age)
                for (int look = 0; look < thing.looks; ++look)
                    found.picks.push_back({.model = thing.model + look, .ways = thing.ways});
        } else if (const auto grows = things().trees.find(name); grows != things().trees.end()) {
            const Tree& tree = grows->second;
            found.tall = found.tall || tree.tall;
            for (int look = 0; look < tree.looks; ++look)
                found.picks.push_back({.tree = tree.number, .look = look, .looks = tree.looks});
        } else {
            found.folk = true;
            const bool one_kind = things().passers.contains(name);
            for (const std::string& kind : one_kind ? std::vector<std::string>{name} : walkers(name, age_)) {
                const Passer& passer = things().passers.at(kind);
                for (int look = 0; look < passer.looks; ++look) found.picks.push_back({.model = passer.model + look});
            }
        }
    }
    return found;
}

double Plots::towards(double way) const { return std::cos((way - viewer_) * std::numbers::pi / 180); }

// The layouts of a kind of plot in the order a cell takes them, the commoner ones likeliest first.
std::vector<int> Plots::order(Filler kind, Cell cell) const {
    std::vector<std::pair<double, int>> ranked;
    for (const auto& [number, often] : offered_[of(kind)])
        ranked.emplace_back(-std::log(std::max(table_hash(cell.row * 59 + cell.col, number, 841), 1e-6)) / often, number);
    std::ranges::stable_sort(ranked, {}, &std::pair<double, int>::first);
    std::vector<int> found;
    for (const auto& [rank, number] : ranked) found.push_back(number);
    return found;
}

// The fence round the plots of a kind in a cell, by its name, or nothing where they lie open to the road.
const std::string* Plots::fence(Filler kind, Cell cell) const {
    const std::vector<std::pair<int, double>>& suits = fences_[of(kind)];
    if (suits.empty()) return nullptr;
    double roll = table_hash(cell.row, cell.col, 851) * sum_of(suits, [](const auto& one) { return one.second; });
    const auto name = [](int number) { return &layouts().all[static_cast<std::size_t>(number)].name; };
    for (const auto& [number, often] : suits) {
        roll -= often;
        if (roll < 0) return name(number);
    }
    return name(suits.back().first);
}

std::vector<LaidOut> Plots::laid(Cell cell, const Sixths& sixths) const {
    const std::vector<std::vector<int>> runs = runs_of(sixths);
    std::vector<LaidOut> found;
    if (runs.empty()) return found;
    const auto [row, col] = cell;
    const auto kind_of = [&](int side) { return sixths[static_cast<std::size_t>(side)]; };
    const auto one_of = [](int number) -> const Layout& { return layouts().all[static_cast<std::size_t>(number)]; };
    std::array<std::vector<int>, FILLERS> orders;
    for (const Filler kind : sixths)
        if (is_plot(kind) && orders[of(kind)].empty()) orders[of(kind)] = order(kind, cell);
    const bool banks = std::ranges::find(sixths, Filler::RIVERSIDE) != sixths.end();
    const bool parted = table_hash(row, col, 861) < rules().parted_cells;
    std::set<int> used;
    bool starred = false;
    const auto add = [&](int number, int side, bool mirrored, int part) { found.push_back({number, side, mirrored, part}); };
    for (const std::vector<int>& run : runs) {
        if (run.size() >= rules().middle_sixths && !banks) {
            const int side = run[run.size() / 2];
            const std::vector<int>& may = orders[of(kind_of(side))];
            const auto middle = std::ranges::find_if(may, [&](int number) { return one_of(number).middle; });
            if (middle != may.end()) {
                starred = starred || one_of(*middle).star;
                add(*middle, side, false, static_cast<int>(found.size()));
            }
        }
        for (std::size_t at = 0; at < run.size();) {
            const int side = run[at];
            const Filler kind = kind_of(side);
            std::size_t to = at + 1;
            while (to < run.size() && kind_of(run[to]) == kind) ++to;
            const int room = static_cast<int>(to - at);
            std::vector<int> suits;
            for (const int number : orders[of(kind)]) {
                const Layout& one = one_of(number);
                if (one.sixths <= room && !one.middle && !(starred && one.star)) suits.push_back(number);
            }
            if (suits.empty()) {
                ++at;
                continue;
            }
            const auto unused = std::ranges::find_if(suits, [&](int number) { return !used.contains(number); });
            const int number = unused == suits.end() ? suits.front() : *unused;
            if (unused == suits.end())
                for (const int one : suits) used.erase(one);
            used.insert(number);
            const Layout& layout = one_of(number);
            starred = starred || layout.star;
            const bool mirrored = table_hash(row * 7 + side, col, 831) < 0.5;
            add(number, side, mirrored, static_cast<int>(found.size()));
            const std::string* round = fence(kind == Filler::RIVERSIDE ? Filler::GARDEN : kind, cell);
            if (round != nullptr)
                for (int n = 0; n < layout.sixths; ++n) {
                    const bool gated = layout.gate && n == (mirrored ? layout.sixths - 1 : 0);
                    const char* form = kind == Filler::RIVERSIDE ? "_banks" : gated ? "_gate" : "";
                    add(layouts().fence(*round + form), run[at + static_cast<std::size_t>(n)], false, 0);
                }
            at += static_cast<std::size_t>(layout.sixths);
            if (!parted || round == nullptr || at >= run.size()) continue;
            const int last = run[at - 1], parting = layouts().parting(*round);
            if (parting == NONE || !rules().parted[of(kind)] || !rules().parted[of(kind_of(run[at]))]) continue;
            if (table_hash(row * 7 + last, col, 871) < rules().parted_sides) add(parting, last, false, 0);
        }
    }
    return found;
}

// Whether something tall at a spot, in metres from its cell's middle, hides a building of the cell behind it.
bool Plots::hides(int built, Point at) const {
    for (int side = 0; side < SIDES; ++side) {
        if ((built >> side & 1) == 0) continue;
        const double turn = side * std::numbers::pi / 3;
        const double x = at.x - rules().feet_out * std::cos(turn), y = at.y - rules().feet_out * std::sin(turn);
        const double nearer = x * to_viewer_.x + y * to_viewer_.y, aside = x * to_viewer_.y - y * to_viewer_.x;
        if (nearer > 0 && nearer < rules().before && std::abs(aside) < rules().beside) return true;
    }
    return false;
}

void Plots::stand(Cell cell, Point middle, const Sixths& sixths, const Free& free, Standing& standing) const {
    const std::vector<LaidOut> all = laid(cell, sixths);
    if (all.empty()) return;
    const auto [row, col] = cell;
    const std::int64_t number = static_cast<std::int64_t>(row) * (1 << 16) + col;
    int built = 0;
    bool centred = false;
    for (int side = 0; side < SIDES; ++side) {
        const Filler kind = sixths[static_cast<std::size_t>(side)];
        if (!is_plot(kind)) built |= 1 << side;
        centred = centred || kind == Filler::RIVERSIDE;
    }
    for (const LaidOut& one : all) centred = centred || layouts().all[static_cast<std::size_t>(one.layout)].middle;
    const double base = rules().down * row + rules().across * col + 0.2 * table_hash(row, col, 811);
    for (const LaidOut& one : all) {
        const Layout& layout = layouts().all[static_cast<std::size_t>(one.layout)];
        const std::vector<Spot>& spots = spots_[static_cast<std::size_t>(one.layout)];
        const std::int64_t seed = number * 31 + one.side * 7 + one.part;
        // Mirrored, a layout over two sixths starts from the second of them.
        const int first = one.side + (one.mirrored ? layout.sixths - 1 : 0);
        const double turn = first * std::numbers::pi / 3, c = std::cos(turn), n = std::sin(turn);
        for (std::size_t nth = 0; nth < spots.size(); ++nth) {
            const auto& [put, choice, like, inner] = spots[nth];
            const auto roll = [&](int salt) { return table_hash(seed, static_cast<std::int64_t>(nth) + 64 * salt, 821); };
            if (roll(4) >= put->often || (!layout.middle && centred && inner)) continue;
            const double aside = one.mirrored ? -put->across : put->across;
            const Point at = {put->out * c - aside * n + put->down * to_viewer_.x + put->strays * (2 * roll(2) - 1),
                              put->out * n + aside * c + put->down * to_viewer_.y + put->strays * (2 * roll(3) - 1)};
            if (choice->tall && hides(built, at)) continue;
            const double share = std::fmod(base + put->salt * 0.317 + (one.part * 8 + like) * rules().apart, 1.0);
            const double among = share * static_cast<double>(choice->picks.size());
            const std::size_t look = std::min(static_cast<std::size_t>(among), choice->picks.size() - 1);
            const Pick& pick = choice->picks[look];
            int way = 0;
            if (put->turn < 0) {
                way = static_cast<int>(roll(1) * SIDES);
            } else {
                // People face the ways roads run, half a sixth on from everything else.
                way = one.mirrored ? -put->turn - (choice->folk ? 1 : 0) : put->turn;
                way = ((way + first) % SIDES + SIDES) % SIDES;
                // What has a front never turns its back to the viewer.
                if (choice->front && towards(60.0 * way) < -1e-6) way = (way + SIDES / 2) % SIDES;
            }
            const Point spot = {middle.x + at.x / rules().metres, middle.y + at.y / rules().metres};
            // A length of fence runs across the way it faces.
            const double facing = way * std::numbers::pi / 3, half = one.layout < layouts().fences ? 0.0 : rules().fence / rules().metres;
            const Point end = {-std::sin(facing) * half, std::cos(facing) * half};
            if (!free({spot.x - end.x, spot.y - end.y}, {spot.x + end.x, spot.y + end.y})) continue;
            const double x = spot.x * CELL_METRES, y = spot.y * CELL_METRES;
            if (pick.model == Pick::NO_MODEL) {
                const double within = std::clamp(among - static_cast<double>(look), 0.001, 0.999);
                standing.tree(pick.tree, x, y, (pick.look + within) / pick.looks);
                continue;
            }
            standing.thing(pick.model, x, y, pick.ways == 0 ? 60.0 * way + 30 : 60.0 * (way % pick.ways));
        }
    }
}

}  // namespace rail::streets
