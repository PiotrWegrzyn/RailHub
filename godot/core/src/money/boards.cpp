#include "boards.hpp"

#include <algorithm>
#include <cmath>

#include "../sums.hpp"
#include "../tables.hpp"
#include "../growth/growth.hpp"
#include "../words.hpp"
#include "goods.hpp"
#include "level_perks.hpp"

namespace rail {

namespace {

const Value& rule(const char* constant) { return table("tiles", constant); }

int whole(const Value& value) { return static_cast<int>(value.integer()); }

const std::vector<GoodsTile>& all_tiles() {
    static const std::vector<GoodsTile> TILES = all_of<GoodsTile>();
    return TILES;
}

struct Era {
    int level, wagons;
    std::vector<GoodsTile> tiles;
};

const std::vector<Era>& eras() {
    static const std::vector<Era> ERAS = [] {
        std::vector<Era> found;
        for (const Value& one : rule("ERAS").list())
            found.push_back({whole(one["level"]), whole(one["wagons"]), names_in<GoodsTile>(one["tiles"])});
        return found;
    }();
    return ERAS;
}

// A tile's level that opens something on the demand board.
struct Opening {
    GoodsTile tile;
    int level;
};

Opening opening(const Value& read) { return {named<GoodsTile>(read[0].text()), whole(read[1])}; }

// What opens a need to a kind of building, or nullptr where it is open as long as there is any.
const Opening* unlock_of(BuildingKind kind, Need need) {
    static const std::unordered_map<int, Opening> UNLOCKS = [] {
        std::unordered_map<int, Opening> found;
        for (const auto& [key, opened] : rule("UNLOCKS").dict()) {
            const auto bar = key.find('|');
            found.emplace(static_cast<int>(named<BuildingKind>(key.substr(0, bar))) * count_of<Need> +
                              static_cast<int>(named<Need>(key.substr(bar + 1))),
                          opening(opened));
        }
        return found;
    }();
    const auto found = UNLOCKS.find(static_cast<int>(kind) * count_of<Need> + static_cast<int>(need));
    return found == UNLOCKS.end() ? nullptr : &found->second;
}

struct Climb {
    int base[2] = {0, 0};  // the level of either board it makes and is wanted its base at, 0 for its first
    double before[2] = {0, 0};
    std::vector<double> supply_steps;
    double demand_step = 0;
};

const Climb& climb_of(GoodsTile tile) {
    static const By<GoodsTile, Climb> CLIMBS = [] {
        By<GoodsTile, Climb> found;
        for (const GoodsTile one : all_tiles()) {
            const std::string name = name_of(one);
            if (const Value* base = rule("BASE_LEVELS").find(name)) {
                for (int i = 0; i < 2; ++i) {
                    found[one].base[i] = whole((*base)[i]);
                    found[one].before[i] = rule("BEFORE_BASE")[name][i].real();
                }
            }
            for (const Value& step : rule("SUPPLY_STEPS")[name].list()) found[one].supply_steps.push_back(step.real());
            found[one].demand_step = rule("DEMAND_STEPS")[name].real();
        }
        return found;
    }();
    return CLIMBS[tile];
}

double price_for(double supply, double demand) {
    static const double POWER = rule("PRICE_POWER").real();
    static const double FALL = rule("SUPPLY_FALL").real();
    return std::pow(demand / supply, POWER) / std::pow(supply, FALL);
}

const char* factor_words(Board board) { return board == Board::SUPPLY ? "supply" : "demand"; }

template <class T>
Dict by_tile(const By<GoodsTile, T>& levels, const By<GoodsTile, int>& there) {
    Dict found;
    for (const GoodsTile tile : all_tiles())
        if (there[tile] > 0) found.set(name_of(tile), levels[tile]);
    return found;
}

By<GoodsTile, int> read_levels(const Value& read) { return {read, 0, whole}; }

int lowest_of(const By<GoodsTile, int>& levels) {
    int found = 0;
    for (const GoodsTile tile : all_tiles())
        if (levels[tile] > 0 && (found == 0 || levels[tile] < found)) found = levels[tile];
    return found;
}

int highest_of(const By<GoodsTile, int>& levels) {
    int found = 0;
    for (const GoodsTile tile : all_tiles()) found = std::max(found, levels[tile]);
    return found;
}

bool can_raise(const By<GoodsTile, int>& levels, GoodsTile tile) {
    static const int MOST_APART = whole(rule("MOST_APART"));
    return levels[tile] > 0 && levels[tile] + 1 - lowest_of(levels) <= MOST_APART;
}

template <class Marked>
bool any_engine_open(const Boards& boards, Marked marked) {
    for (const auto& [name, engine] : table("trains", "ENGINES").dict())
        if (marked(engine["power"].text()) && boards.engine_open(name)) return true;
    return false;
}

}  // namespace

std::optional<GoodsTile> tile_of(Good good) {
    static const By<Good, std::optional<GoodsTile>> TILE_OF(rule("TILE_OF"), std::nullopt, [](const Value& one) {
        return std::optional(named<GoodsTile>(one.text()));
    });
    return TILE_OF[good];
}

const std::vector<Good>& goods_of(GoodsTile tile) {
    static const By<GoodsTile, std::vector<Good>> TILE_GOODS(rule("TILE_GOODS"), {}, names_in<Good>);
    return TILE_GOODS[tile];
}

int last_era() { return static_cast<int>(eras().size()); }

int good_era(Good good) {
    static const By<Good, int> ERAS = [] {
        By<Good, int> found(1);
        for (const Good one : all_of<Good>())
            if (const auto tile = tile_of(one)) found[one] = whole(rule("TILE_ERAS")[name_of(*tile)]);
        for (const auto& [name, era] : rule("GOOD_ERAS").dict()) found[named<Good>(name)] = whole(era);
        return found;
    }();
    return ERAS[good];
}

int need_era(Need need) {
    int found = 0;
    for (const Good good : fits(need)) found = found == 0 ? good_era(good) : std::min(found, good_era(good));
    return std::max(found, 1);
}

int kind_era(BuildingKind kind) {
    static const By<BuildingKind, int> ERAS = [] {
        By<BuildingKind, int> found(1);
        const auto buyers = names_in<BuildingKind>(rule("ERA_BUYERS"));
        for (const BuildingKind one : all_of<BuildingKind>()) {
            const std::string name = name_of(one);
            if (const Value* own = rule("KIND_ERAS").find(name)) {
                found[one] = whole(*own);
            } else if (const Value* made = table("goods", "MAKES").find(name); made != nullptr && !made->dict().empty()) {
                int first = last_era();
                for (const auto& [good, amount] : made->dict()) first = std::min(first, good_era(named<Good>(good)));
                found[one] = first;
            } else if (std::ranges::find(buyers, one) != buyers.end()) {
                for (const auto& [need, amount] : table("goods", "NEEDS")[name].dict())
                    found[one] = std::max(found[one], need_era(named<Need>(need)));
            }
        }
        return found;
    }();
    return ERAS[kind];
}

double level_step(Board board, GoodsTile tile, int level) {
    static const std::vector<int> PERIODS = [] {
        std::vector<int> found;
        for (const Value& one : rule("PERIODS").list()) found.push_back(whole(one));
        return found;
    }();
    const Climb& growth = climb_of(tile);
    const int step = level + 1;
    const auto at = static_cast<std::size_t>(board);
    if (growth.base[at] != 0 && step <= growth.base[at]) return growth.before[at];
    if (board == Board::DEMAND) return growth.demand_step;
    std::size_t period = 0;
    for (std::size_t i = 0; i < PERIODS.size(); ++i)
        if (PERIODS[i] < step) period = i;
    return growth.supply_steps[period];
}

double level_factor(Board board, GoodsTile tile, int entry, int level) {
    const int own = climb_of(tile).base[static_cast<std::size_t>(board)];
    const int base = own != 0 ? own : entry;
    Sum added, taken;
    for (int each = base; each < level; ++each) added += level_step(board, tile, each);
    for (int each = level; each < base; ++each) taken += level_step(board, tile, each);
    return 1.0 + added - taken;
}

double YearBoards::make_factor(Good good) const {
    const auto tile = tile_of(good);
    return tile ? made[*tile] : 1.0;
}

double YearBoards::want_factor(Need need) const {
    std::vector<GoodsTile> tiles;
    for (const Good good : fits(need)) {
        const auto tile = tile_of(good);
        if (tile && std::ranges::find(tiles, *tile) == tiles.end()) tiles.push_back(*tile);
    }
    if (tiles.empty()) return 1.0;
    Sum all;
    for (const GoodsTile tile : tiles) all += wanted[tile];
    return all / static_cast<double>(tiles.size());
}

double YearBoards::price(Good good) const {
    const auto tile = tile_of(good);
    return markup * (tile ? price_for(made[*tile], wanted[*tile]) : price_for(1.0, 1.0));
}

int YearBoards::wagons() const { return eras()[static_cast<std::size_t>(era - 1)].wagons; }

Boards::Boards(Game& game) : game_(game) {
    for (const GoodsTile tile : eras().front().tiles)
        supply_[tile] = demand_[tile] = supply_entry_[tile] = demand_entry_[tile] = 1;
}

void Boards::load(const Dict& start) {
    const Value* read = start.find("tiles");
    if (read == nullptr) return;
    supply_ = read_levels((*read)["supply"]);
    demand_ = read_levels((*read)["demand"]);
    supply_entry_ = read_levels((*read)["supply_entry"]);
    demand_entry_ = read_levels((*read)["demand_entry"]);
    era_ = whole((*read)["era"]);
    markup_ = (*read)["markup"].real();
    all_open_ = (*read)["all_open"].truth();
    for (const auto& [era, year] : (*read)["era_years"].dict()) era_years_[std::stoi(era)] = whole(year);
    for (const Board board : all_of<Board>()) picks(board) = names_in<GoodsTile>((*read)["picks"][name_of(board)]);
    for (const auto& [year, one] : (*read)["years"].dict()) {
        asked_ = {};
        YearBoards& boards = years_[std::stoi(year)];
        boards.era = whole(one["era"]);
        boards.markup = markup_;
        std::size_t at = 0;
        for (const GoodsTile tile : all_tiles()) {
            if (at == one["supply"].list().size()) break;
            boards.supply[tile] = whole(one["supply"][at]);
            boards.demand[tile] = whole(one["demand"][at]);
            boards.made[tile] = one["made"][at].real();
            boards.wanted[tile] = one["wanted"][at].real();
            ++at;
        }
    }
}

void Boards::save(Dict& start) const {
    Dict era_years, years, picked;
    for (const auto& [era, year] : era_years_) era_years.set(std::to_string(era), year);
    for (const auto& [year, boards] : years_) {
        List supply, demand, made, wanted;
        for (const GoodsTile tile : all_tiles()) {
            if (boards.supply[tile] == 0) continue;
            supply.push_back(boards.supply[tile]);
            demand.push_back(boards.demand[tile]);
            made.push_back(boards.made[tile]);
            wanted.push_back(boards.wanted[tile]);
        }
        years.set(std::to_string(year), Dict{{"era", boards.era},
                                             {"supply", std::move(supply)},
                                             {"demand", std::move(demand)},
                                             {"made", std::move(made)},
                                             {"wanted", std::move(wanted)}});
    }
    for (const Board board : all_of<Board>())
        picked.set(name_of(board), listed(picks(board), [](GoodsTile tile) { return name_of(tile); }));
    start.set("tiles", Dict{{"supply", by_tile(supply_, supply_)},
                            {"demand", by_tile(demand_, demand_)},
                            {"supply_entry", by_tile(supply_entry_, supply_)},
                            {"demand_entry", by_tile(demand_entry_, demand_)},
                            {"era", era_},
                            {"era_years", std::move(era_years)},
                            {"markup", markup_},
                            {"all_open", all_open_},
                            {"picks", std::move(picked)},
                            {"years", std::move(years)}});
}

void Boards::month(const Turn& turn) {
    news_.clear();
    if (turn.new_year()) this->turn(turn.year);
}

const YearBoards& Boards::of_year(int year) const {
    if (asked_.second != nullptr && asked_.first == year) return *asked_.second;
    static const YearBoards BASE;
    static const int FIRST_YEAR = whole(rule("FIRST_YEAR"));
    if (year < FIRST_YEAR || years_.empty()) return BASE;
    const auto found = years_.find(year);
    asked_ = {year, found != years_.end() ? &found->second : &years_.rbegin()->second};
    return *asked_.second;
}

int Boards::era_year(int era) const {
    const auto found = era_years_.find(era);
    return found == era_years_.end() ? 0 : found->second;
}

double Boards::market_price(Good good) const { return price_of(good) * price(good); }

double Boards::freight(Good good) const { return freight_of(good) * price(good); }

bool Boards::engine_open(std::string_view engine) const {
    const Opening opened = opening(table("trains", "OPENED_BY")[engine]);
    return now().supply[opened.tile] >= opened.level;
}

bool Boards::electric_open() const {
    return any_engine_open(*this, [](const std::string& power) { return power == name_of(Power::ELECTRIC); });
}

bool Boards::maglev_open() const {
    return any_engine_open(*this, [](const std::string& power) { return power == name_of(Power::MAGLEV); });
}

bool Boards::quadruple_open() const { return wagons() >= whole(table("railway", "QUADRUPLE_ERA")); }

bool Boards::mixed_cars_open() const { return era() >= whole(table("railway", "MIXED_CARS_ERA")); }

bool Boards::bridge_open(Bridge bridge) const {
    const Value* opened = rule("BRIDGES_OPENED_BY").find(name_of(bridge));
    if (opened == nullptr) return true;
    return now().level(named<Board>((*opened)[0].text()), named<GoodsTile>((*opened)[1].text())) >= whole((*opened)[2]);
}

std::vector<std::string> Boards::engines() const {
    std::vector<std::string> found;
    for (const auto& [name, engine] : table("trains", "ENGINES").dict())
        if (engine_open(name)) found.push_back(name);
    return found;
}

bool Boards::need_exists(Need need, int year) const { return need_year(need) <= year && era_come(need_era(need), year); }

bool Boards::takes(BuildingKind kind, Need need, int year) const {
    const Opening* unlock = unlock_of(kind, need);
    return unlock == nullptr || all_open_ || of_year(year).demand[unlock->tile] >= unlock->level;
}

std::string opened_from(BuildingKind kind, Need need) {
    if (const Opening* unlock = unlock_of(kind, need)) return name_of(unlock->tile) + " demand " + std::to_string(unlock->level);
    if (const int era = need_era(need); era > 1) return "era " + std::to_string(era);
    const int year = need_year(kind, need);
    return year == 0 ? "" : std::to_string(year);
}

bool Boards::kind_opened(BuildingKind kind, int year) const {
    const Value* read = rule("KIND_OPENED_BY").find(name_of(kind));
    if (read == nullptr || all_open_) return true;
    const Opening opened = opening(*read);
    return of_year(year).demand[opened.tile] >= opened.level;
}

bool Boards::dropped(Need need, Good good, int year) const {
    static const auto DROPS = [] {
        std::vector<std::pair<std::pair<Need, Good>, Opening>> found;
        for (const auto& [key, opened] : rule("DROPS").dict()) {
            const auto bar = key.find('|');
            found.push_back({{named<Need>(key.substr(0, bar)), named<Good>(key.substr(bar + 1))}, opening(opened)});
        }
        return found;
    }();
    for (const auto& [what, opened] : DROPS)
        if (what.first == need && what.second == good) return of_year(year).demand[opened.tile] >= opened.level;
    return false;
}

std::vector<Good> Boards::handed_out(Need need, int year) const {
    std::vector<Good> found = rail::handed_out(need);
    std::erase_if(found, [&](Good good) { return dropped(need, good, year); });
    return found;
}

double Boards::entry_want(BuildingKind kind, Need need) const {
    const int era = kind_era(kind);
    const int year = era > 1 ? era_year(era) : 0;
    return year == 0 ? 1.0 : of_year(year).want_factor(need);
}

int Boards::picks_left(Board board) const {
    return whole(rule(board == Board::SUPPLY ? "SUPPLY_PICKS" : "DEMAND_PICKS")) - static_cast<int>(picks(board).size());
}

Boards::Levels Boards::planned(Board board) const {
    Levels found = levels(board);
    for (const GoodsTile tile : picks(board)) ++found[tile];
    return found;
}

bool Boards::can_pick(Board board, GoodsTile tile) const {
    return picks_left(board) > 0 && can_raise(planned(board), tile);
}

bool Boards::pick(Board board, GoodsTile tile) {
    if (!can_pick(board, tile)) return false;
    picks(board).push_back(tile);
    return true;
}

void Boards::unpick(Board board, GoodsTile tile) {
    std::vector<GoodsTile> kept = picks(board);
    const auto last = std::find(kept.rbegin(), kept.rend(), tile);
    if (last == kept.rend()) return;
    kept.erase(last.base() - 1, kept.end());
    picks(board).clear();
    for (const GoodsTile each : kept) pick(board, each);
}

bool Boards::can_confirm(Board board) const {
    if (picks_left(board) == 0) return true;
    return std::ranges::none_of(all_tiles(), [&](GoodsTile tile) { return can_pick(board, tile); });
}

double Boards::planned_price(GoodsTile tile, const Levels& supply, const Levels& demand) const {
    return markup_ * price_for(level_factor(Board::SUPPLY, tile, supply_entry_[tile], supply[tile]),
                               level_factor(Board::DEMAND, tile, demand_entry_[tile], demand[tile]));
}

void Boards::turn_until(int year) {
    static const int FIRST_YEAR = whole(rule("FIRST_YEAR"));
    for (int each = years_.empty() ? FIRST_YEAR : years_.rbegin()->first + 1; each <= year; ++each) turn(each);
    news_.clear();
}

void Boards::mark_up(double markup) {
    markup_ = markup;
    for (auto& [year, boards] : years_) boards.markup = markup;
}

void Boards::turn(int year) {
    for (const Board board : all_of<Board>()) {
        Levels& now = levels(board);
        for (const GoodsTile tile : picks(board))
            if (can_raise(now, tile)) ++now[tile];
        for (int left = picks_left(board); left > 0; --left) {
            const int lowest = lowest_of(now);
            ++now[*std::ranges::find_if(all_tiles(), [&](GoodsTile tile) { return now[tile] == lowest; })];
        }
        picks(board).clear();
    }
    while (era_ < last_era()) {
        const int supply_low = lowest_of(supply_);
        const Era& coming = eras()[static_cast<std::size_t>(era_)];
        if (supply_low < coming.level) break;
        era_years_[++era_] = year;
        const int demand_low = lowest_of(demand_);
        for (const GoodsTile tile : coming.tiles) {
            supply_[tile] = supply_entry_[tile] = supply_low;
            demand_[tile] = demand_entry_[tile] = demand_low;
        }
        news_.push_back(era_news(era_));
    }
    asked_ = {};
    YearBoards& boards = years_[year];
    boards = {};
    boards.supply = supply_;
    boards.demand = demand_;
    boards.era = era_;
    boards.markup = markup_;
    for (const GoodsTile tile : all_tiles()) {
        if (supply_[tile] == 0) continue;
        boards.made[tile] = level_factor(Board::SUPPLY, tile, supply_entry_[tile], supply_[tile]);
        boards.wanted[tile] = level_factor(Board::DEMAND, tile, demand_entry_[tile], demand_[tile]);
    }
}

int Boards::era_start(Board board) const {
    const auto came = era_ == 1 ? years_.end() : years_.find(era_year(era_));
    if (came == years_.end()) return era_ == 1 ? 1 : lowest_of(levels(board));
    return lowest_of(board == Board::SUPPLY ? came->second.supply : came->second.demand);
}

Value Boards::cards(Board board) const {
    static constexpr int MARKS_AHEAD[] = {6, 3};
    static constexpr int MARKS_MOST[] = {14, 10};
    const Levels supply = planned(Board::SUPPLY), demand = planned(Board::DEMAND);
    const Levels& planned = board == Board::SUPPLY ? supply : demand;
    const auto at = static_cast<std::size_t>(board);
    const int last_mark = highest_of(planned) + MARKS_AHEAD[at];
    const int first_mark = std::max(era_start(board), last_mark - MARKS_MOST[at] + 1);
    const By<BuildingKind, bool> orderable = game_.module<Growth>().orderable();
    List cards;
    for (const GoodsTile tile : all_tiles()) {
        if (levels(board)[tile] == 0) continue;
        const int level = planned[tile], picked = level - levels(board)[tile];
        const bool can = can_pick(board, tile);
        const double price = now().price(goods_of(tile).front()), coming = planned_price(tile, supply, demand);
        Value then;
        if (picked > 0) {
            then = coming;
        } else if (can) {
            Levels up = planned;
            ++up[tile];
            then = board == Board::SUPPLY ? planned_price(tile, up, demand) : planned_price(tile, supply, up);
        }
        const double step = level_step(board, tile, level);
        List marks;
        for (int mark = first_mark; mark <= last_mark; ++mark) {
            const auto found = perks(board, tile, mark);
            marks.push_back(Dict{
                {"level", mark},
                {"adds", "+" + percent(level_step(board, tile, mark - 1)) + " " + factor_words(board)},
                {"perks", listed(found, [](const LevelPerk& perk) {
                     return Dict{{"kind", name_of(perk.kind)}, {"text", perk.text}};
                 })}});
        }
        Dict card = {{"tile", name_of(tile)},
                     {"level", levels(board)[tile]},
                     {"picked", picked},
                     {"can_pick", can},
                     {"step", step},
                     {"adds", "+" + percent(step) + " " + factor_words(board)},
                     {"price", price},
                     {"before", picked > 0 ? price : coming},
                     {"then", std::move(then)},
                     {"line", level_line(board, tile, level + 1)},
                     {"goods", listed(goods_of(tile), [](Good good) { return name_of(good); })},
                     {"marks", std::move(marks)}};
        if (board == Board::DEMAND) {
            const auto next = next_unlock(tile, level);
            card.set("opens", next ? Value(Dict{{"level", next->level},
                                                {"text", next->text},
                                                {"need", name_of(next->need)},
                                                {"next", next->level == level + 1}})
                                   : Value());
            card.set("unlocks", listed(unlock_levels(tile), [&](int each) {
                         return Dict{{"level", each}, {"text", opened_at(tile, each)}};
                     }));
        } else {
            card.set("puts_up", puts_up(tile, level + 1));
            card.set("odds", supply_odds(tile, level + 1, orderable));
        }
        cards.push_back(std::move(card));
    }
    return Dict{{"picks_left", picks_left(board)}, {"can_confirm", can_confirm(board)}, {"cards", std::move(cards)}};
}

Value Boards::boards() const {
    const bool choosing = game_.waiting();
    Dict found = {{"year", year()},
                  {"choosing", choosing ? Value(game_.clock.year()) : Value()},
                  {"era", era_},
                  {"era_since", era_year(era_)},
                  {"wagons", wagons()},
                  {"lowest_supply", lowest_of(supply_)}};
    Value next;
    if (era_ < last_era())
        next = Dict{{"era", era_ + 1}, {"level", eras()[static_cast<std::size_t>(era_)].level}, {"text", era_text(era_ + 1)}};
    found.set("next_era", std::move(next));
    for (const Board board : all_of<Board>()) found.set(name_of(board), cards(board));
    return found;
}

void Boards::enter(Api& api) {
    api.question("boards", [this](const Args&) { return boards(); });
    api.question("prices", [this](const Args& args) -> Value {
        const YearBoards& boards = of_year(args.integer("year", year()));
        Dict found;
        for (const Good good : all_of<Good>())
            found.set(name_of(good),
                      Dict{{"price", price_of(good) * boards.price(good)}, {"freight", freight_of(good) * boards.price(good)}});
        return found;
    });
    api.question("price_history", [this](const Args&) -> Value {
        List years;
        for (const auto& [year, boards] : years_) {
            Dict tiles;
            for (const GoodsTile tile : all_tiles()) {
                if (boards.supply[tile] == 0) continue;
                tiles.set(name_of(tile), Dict{{"supply", boards.supply[tile]},
                                              {"demand", boards.demand[tile]},
                                              {"made", boards.made[tile]},
                                              {"wanted", boards.wanted[tile]},
                                              {"price", boards.price(goods_of(tile).front())}});
            }
            years.push_back(Dict{{"year", year}, {"era", boards.era}, {"tiles", std::move(tiles)}});
        }
        return years;
    });
    api.question("open", [this](const Args&) -> Value {
        List bridges;
        for (const Bridge bridge : all_of<Bridge>())
            if (bridge_open(bridge)) bridges.push_back(name_of(bridge));
        return Dict{{"engines", listed(engines(), [](const std::string& name) { return name; })},
                    {"bridges", std::move(bridges)},
                    {"electric", electric_open()},
                    {"maglev", maglev_open()},
                    {"quadruple", quadruple_open()},
                    {"mixed_cars", mixed_cars_open()},
                    {"wagons", wagons()},
                    {"era", era()}};
    });
    api.question("note_tiles", [this](const Args&) -> Value {
        Dict prices;
        List bridges;
        for (const Good good : all_of<Good>()) prices.set(name_of(good), market_price(good));
        for (const Bridge bridge : all_of<Bridge>())
            if (bridge_open(bridge)) bridges.push_back(name_of(bridge));
        const YearBoards& boards = now();
        return Dict{{"supply", by_tile(boards.supply, boards.supply)},
                    {"demand", by_tile(boards.demand, boards.supply)},
                    {"made", by_tile(boards.made, boards.supply)},
                    {"wanted", by_tile(boards.wanted, boards.supply)},
                    {"era", era()},
                    {"prices", std::move(prices)},
                    {"engines", listed(engines(), [](const std::string& name) { return name; })},
                    {"bridges", std::move(bridges)},
                    {"electric", electric_open()},
                    {"maglev", maglev_open()},
                    {"quadruple", quadruple_open()}};
    });
    api.action("pick_card", [this](const Args& args) -> Value {
        if (!game_.waiting()) return refused("Cards are picked as a year begins");
        const auto board = named<Board>(args.text("board"));
        const auto tile = named<GoodsTile>(args.text("tile"));
        if (pick(board, tile)) return done();
        return refused(picks_left(board) == 0 ? "All the cards of this board are picked"
                                              : "No tile may get more than " + std::to_string(whole(rule("MOST_APART"))) +
                                                    " levels above the lowest on its board");
    });
    api.action("unpick_card", [this](const Args& args) -> Value {
        unpick(named<Board>(args.text("board")), named<GoodsTile>(args.text("tile")));
        return done();
    });
    api.action("confirm_cards", [this](const Args&) -> Value {
        if (!game_.waiting()) return refused("Cards are picked as a year begins");
        for (const Board board : all_of<Board>())
            if (!can_confirm(board)) return refused("Pick " + counted(picks_left(board)) + " more on " + name_of(board));
        confirmed_ = game_.clock.year();
        return done();
    });
}

}  // namespace rail
