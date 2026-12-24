#include "level_perks.hpp"

#include <algorithm>
#include <map>
#include <set>
#include <tuple>

#include "../tables.hpp"
#include "../words.hpp"

namespace rail {

namespace {

constexpr int UNLOCK_AHEAD = 2;

const Value& rule(const char* constant) { return table("tiles", constant); }

int whole(const Value& value) { return static_cast<int>(value.integer()); }

const Value& era_rule(int era) { return rule("ERAS")[era - 1]; }

std::string joined(const std::vector<std::string>& parts, std::string_view between) {
    std::string found;
    for (const std::string& part : parts) found += (found.empty() ? "" : std::string(between)) + part;
    return found;
}

struct Buyer {
    int level;
    std::string kind, need;
    auto operator<=>(const Buyer&) const = default;
};

const std::vector<Buyer>& unlocks_of(GoodsTile tile) {
    static const By<GoodsTile, std::vector<Buyer>> UNLOCKS = [] {
        By<GoodsTile, std::vector<Buyer>> found;
        for (const auto& [key, opened] : rule("UNLOCKS").dict()) {
            const auto bar = key.find('|');
            found[named<GoodsTile>(opened[0].text())].push_back({whole(opened[1]), key.substr(0, bar), key.substr(bar + 1)});
        }
        for (const GoodsTile one : all_of<GoodsTile>()) std::ranges::sort(found[one]);
        return found;
    }();
    return UNLOCKS[tile];
}

// Kinds of building in words, big and mega ones counted with the plain one.
std::string kinds_in_words(const std::vector<std::string>& names) {
    std::set<std::string> plain;
    for (std::string name : names) {
        for (const std::string_view size : {"big ", "mega "})
            if (name.starts_with(size)) name.erase(0, size.size());
        plain.insert(name);
    }
    std::vector<std::string> many;
    for (const std::string& name : plain) many.push_back(several(name));
    if (many.size() <= 2) return joined(many, " and ");
    return many[0] + ", " + many[1] + " and " + std::to_string(many.size() - 2) + " more";
}

std::string bridge_text(const std::string& bridge) {
    const Value& kind = table("track_rules", "BRIDGES")[bridge];
    const int tracks = whole(kind["tracks"]);
    return "New bridge: " + kind["name"].text() + ", " +
           (tracks == 1 ? std::string("one track") : std::to_string(tracks) + " tracks") + ", trains at " +
           percent(kind["speed_factor"].real()) + (kind["over_track"].truth() ? ", and flyovers over track" : "");
}

std::vector<LevelPerk> found_perks(Board board, GoodsTile tile, int level) {
    const std::string board_name = name_of(board), tile_name = name_of(tile);
    std::vector<LevelPerk> found;
    if (board == Board::SUPPLY) {
        for (int era = 2; era <= last_era(); ++era)
            if (whole(era_rule(era)["level"]) == level) found.push_back({Perk::ERA, era_text(era)});
        for (const auto& [name, opened] : table("trains", "OPENED_BY").dict())
            if (opened[0].text() == tile_name && whole(opened[1]) == level)
                found.push_back(
                    {Perk::ENGINE, "New engine for sale: " + table("trains", "ENGINES")[name]["title"].text()});
    }
    for (const auto& [bridge, opened] : rule("BRIDGES_OPENED_BY").dict())
        if (opened[0].text() == board_name && opened[1].text() == tile_name && whole(opened[2]) == level)
            found.push_back({Perk::BRIDGE, bridge_text(bridge)});
    if (board == Board::DEMAND)
        if (std::string buyers = opened_at(tile, level); !buyers.empty())
            found.push_back({Perk::BUYERS, std::move(buyers)});
    return found;
}

int closing(const Value& orders, int level) {
    const Value* from = orders.find("closes_from");
    return from != nullptr && level >= whole(*from) ? whole(orders["closes"]) : 0;
}

std::string orders_line(GoodsTile tile, int level) {
    const Value& orders = rule("SUPPLY_ORDERS")[name_of(tile)];
    std::vector<std::string> kinds;
    for (const auto& [kind, odds] : orders["odds"].dict()) kinds.push_back(kind);
    if (const int closes = closing(orders, level))
        return "Closes " + std::to_string(closes) + " \u00d7 " + joined(kinds, " or ");
    const int many = whole(orders["each"]);
    if (many == 0 || kinds.empty()) return "";
    if (kinds.size() == 1) return "Puts up " + (many == 1 ? "" : std::to_string(many) + " \u00d7 ") + kinds[0];
    return "Puts up " + std::to_string(many) + (orders["big"].truth() ? " big works" : "") + " drawn from " +
           std::to_string(kinds.size()) + " kinds";
}

}  // namespace

std::string era_news(int era) {
    const Value& rules = era_rule(era);
    std::vector<std::string> tiles, goods;
    for (const Value& tile : rules["tiles"].list()) tiles.push_back(tile.text());
    for (const Good good : all_of<Good>())
        if (good_era(good) == era) goods.push_back(name_of(good));
    return "A new era: wagons of generation " + std::to_string(whole(rules["wagons"])) +
           (tiles.empty() ? "" : " and new tiles: " + joined(tiles, ", ")) + "." +
           (goods.empty() ? "" : " From now on buildings make " + joined(goods, ", ") + ".");
}

std::string era_text(int era) {
    std::string brings = capital(era_news(era).substr(std::string_view("A new era: ").size()));
    std::set<std::string> built;
    for (const auto& [kind, at] : rule("KIND_ERAS").dict())
        if (whole(at) == era) built.insert(kind);
    if (!built.empty()) brings += " New buildings: " + joined({built.begin(), built.end()}, ", ") + ".";
    return "Era " + std::to_string(era) + " comes once every supply tile is at level " +
           std::to_string(whole(era_rule(era)["level"])) + ". " + brings;
}

const std::vector<LevelPerk>& perks(Board board, GoodsTile tile, int level) {
    static std::map<std::tuple<Board, GoodsTile, int>, std::vector<LevelPerk>> found;
    const auto [at, fresh] = found.try_emplace({board, tile, level});
    if (fresh) at->second = found_perks(board, tile, level);
    return at->second;
}

std::string level_line(Board board, GoodsTile tile, int level) {
    std::vector<std::string> parts;
    if (board == Board::SUPPLY)
        if (std::string orders = orders_line(tile, level); !orders.empty()) parts.push_back(std::move(orders));
    for (const LevelPerk& perk : perks(board, tile, level)) {
        if (perk.kind == Perk::BUYERS) return joined(parts, "; ");
        parts.push_back(perk.kind == Perk::ERA ? "May bring a new era" : perk.text);
    }
    return parts.empty() ? "Nothing new: only more " + name_of(board) : joined(parts, "; ");
}

std::vector<int> unlock_levels(GoodsTile tile) {
    std::set<int> found;
    for (const Buyer& one : unlocks_of(tile)) found.insert(one.level);
    return {found.begin(), found.end()};
}

std::string opened_at(GoodsTile tile, int level) {
    std::vector<std::string> kinds;
    std::set<std::string> needs;
    for (const Buyer& one : unlocks_of(tile)) {
        if (one.level != level) continue;
        kinds.push_back(one.kind);
        needs.insert(one.need);
    }
    if (kinds.empty()) return "";
    return capital(kinds_in_words(kinds)) + " take " + joined({needs.begin(), needs.end()}, ", ");
}

std::optional<Unlock> next_unlock(GoodsTile tile, int level) {
    for (const Buyer& one : unlocks_of(tile))
        if (one.level > level && one.level <= level + UNLOCK_AHEAD)
            return Unlock{one.level, named<Need>(one.need), opened_at(tile, one.level)};
    return std::nullopt;
}

int puts_up(GoodsTile tile, int level) {
    const Value& orders = rule("SUPPLY_ORDERS")[name_of(tile)];
    return closing(orders, level) ? 0 : whole(orders["each"]);
}

Dict supply_odds(GoodsTile tile, int level, const By<BuildingKind, bool>& orderable) {
    const Value& orders = rule("SUPPLY_ORDERS")[name_of(tile)];
    Dict found;
    if (closing(orders, level) == 0)
        for (const auto& [kind, odds] : orders["odds"].dict()) found.set(kind, orderable[named<BuildingKind>(kind)] ? odds : Value(0));
    return found;
}

}  // namespace rail
