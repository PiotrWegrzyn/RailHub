// Building by name: what each thing would cost where the player points, and doing it.
#include <algorithm>

#include "../money/boards.hpp"
#include "../money/money.hpp"
#include "../money/prices.hpp"
#include "../tables.hpp"
#include "../trade/trade.hpp"
#include "../words.hpp"
#include "building.hpp"
#include "sites.hpp"

namespace rail {

std::optional<Ends> ends_of(const Args& args) {
    const Value* given = args.find("ends");
    if (given == nullptr) return std::nullopt;
    const int one = static_cast<int>((*given)[0].integer()), other = static_cast<int>((*given)[1].integer());
    return Ends{std::min(one, other), std::max(one, other)};
}

TrackWish wish_of(const Args& args) {
    TrackWish wish;
    wish.width = named<TrackWidth>(args.text("width", name_of(TrackWidth::SINGLE)));
    wish.electric = args.truth("electric");
    wish.maglev = args.truth("maglev");
    if (args.has("bridge")) wish.bridge = named<Bridge>(args.text("bridge"));
    return wish;
}

namespace {

Value as_ends(Ends ends) { return List{ends[0], ends[1]}; }

BulldozeFilter only_of(const Args& args) {
    return args.truth("only_track") ? BulldozeFilter::TRACKS : BulldozeFilter::EVERYTHING;
}

std::string words_for(const Construction& one, const Constructions& built) {
    if (const auto* building = std::get_if<Building>(&one)) return name_of(building->kind);
    if (const auto* annex = std::get_if<Annex>(&one)) return name_of(annex->facility);
    const auto* track = std::get_if<Track>(&one);
    if (track == nullptr) return "station";
    return name_of(track->width) + (track->maglev ? " maglev" : track->electric ? " electric" : "") + " track" +
           (track->bed == TrackBed::GROUND ? "" : " on a " + bed_name(track->bed, track->bridge, built.is_flyover(*track)));
}

}  // namespace

void Works::enter_building(Api& api) {
    const auto told = [this](const Quote& quote) {
        return Dict{{"price", quote.price ? Value(*quote.price) : Value()},
                    {"site", quote.site},
                    {"problem", quote.problem},
                    {"moved", quote.moved},
                    {"angering", quote.angering},
                    {"leaving", listed(quote.leaving, [](const Building& one) {
                         return Dict{{"cell", one.cell}, {"kind", name_of(one.kind)}};
                     })},
                    {"affordable", quote.price && game_.module<Money>().can_afford(*quote.price)}};
    };

    api.question("building_choices", [this](const Args&) -> Value {
        const Boards& boards = game_.module<Boards>();
        Dict facilities;
        for (const Facility one : all_of<Facility>())
            if (rules_of(one).placed) facilities.set(name_of(one), facility_costs(one));
        return Dict{{"station", station_price(era())},
                    {"facilities", facilities},
                    {"electric", boards.electric_open()},
                    {"maglev", boards.maglev_open()},
                    {"quadruple", boards.quadruple_open()},
                    {"quadruple_era", table("railway", "QUADRUPLE_ERA")},
                    {"bridges", listed(all_of<Bridge>(),
                                       [&](Bridge one) {
                                           const BridgeKind& kind = bridge_kind(one);
                                           return Dict{{"bridge", name_of(one)},     {"name", kind.name},
                                                       {"open", boards.bridge_open(one)}, {"from", bridge_opened_from(one)},
                                                       {"tracks", kind.tracks},      {"electric", kind.electric},
                                                       {"maglev", kind.maglev},      {"over_track", kind.over_track}};
                                       })},
                    {"anger", anger_},
                    {"anger_each", table("anger", "ANGER_PER_BUILDING")},
                    {"dearer", surcharge(anger_)},
                    {"cools_to", cooled(anger_)},
                    {"cools_in", cooling_year(boards.year() + 1)}};
    });
    api.question("way_found", [this](const Args& args) -> Value {
        return plan_on(args.cell("from"), args.cell("to"), wish_of(args), args.real("ms"));
    });
    api.question("track_quote", [this, told](const Args& args) -> Value {
        const std::optional<Route> route = plan(args.cell("from"), args.cell("to"), wish_of(args));
        if (!route) {
            Quote none;
            none.problem = "No way for track to get there.";
            return told(none);
        }
        const Quote quote = track_quote(*route);
        Dict found = told(quote);
        found.set("cells", quote.cells);
        found.set("way", listed(route->cells, [](Cell one) { return one; }));
        found.set("pieces", listed(route->pieces, [this](const Route::Piece& one) {
                      Value piece = as_value(one.track);
                      piece.dict().set("laid", stands(game_.built.rails(), one.track));
                      return piece;
                  }));
        List turns;
        for (const auto& [cell, ends] : route->turns)
            turns.push_back(Dict{{"cell", cell}, {"ends", as_ends(ends)}});
        found.set("turns", turns);
        return found;
    });
    api.question("station_quote", [this, told](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        const std::optional<Cell> moving = args.has("station") ? std::optional(args.cell("station")) : std::nullopt;
        Dict found = told(station_quote(cell, ends_of(args), moving));
        found.set("ends", as_ends(station_lies(cell)));
        return found;
    });
    api.question("platform_quote", [this, told](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        Dict found = told(platform_quote(cell));
        found.set("ends", as_ends(station_lies(cell)));
        return found;
    });
    api.question("facility_quote", [this, told](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        const Facility facility = named<Facility>(args.text("facility"));
        const Quote quote = facility_quote(args.cell("station"), facility, cell);
        Dict found = told(quote);
        found.set("facility_price", facility_costs(facility));
        found.set("affordable",
                  quote.price && game_.module<Money>().can_afford(*quote.price + facility_costs(facility)));
        found.set("ends", as_ends(apart() ? Ends{0, game_.land.grid().opposite(0)} : station_lies(cell)));
        return found;
    });
    api.question("contents", [this](const Args& args) -> Value {
        const Cell cell = args.cell("cell");
        std::vector<std::pair<std::string, int>> counts;
        const auto count = [&](const std::string& name) {
            const auto found = std::ranges::find(counts, name, &std::pair<std::string, int>::first);
            if (found == counts.end())
                counts.emplace_back(name, 1);
            else
                ++found->second;
        };
        for (const Construction& one : game_.built.at(cell)) count(words_for(one, game_.built));
        // The track of a railway on small squares, in the kinds of it that lie in the cell.
        if (apart()) {
            const Constructions& rails = game_.built.rails();
            const Grid& grid = rails.land().grid();
            std::set<std::string> kinds;
            for (int down = 0; down < grid.fine(); ++down)
                for (int across = 0; across < grid.fine(); ++across)
                    for (const Track& piece : rails.track_at({cell.row * grid.fine() + down, cell.col * grid.fine() + across}))
                        kinds.insert(words_for(piece, rails));
            for (const std::string& kind : kinds) count(kind);
        }
        const Kinds& kinds = game_.module<Trade>().kinds();
        Dict bonus;
        for (const Building& one : game_.built.buildings_at(cell)) {
            const KindYear& rules = kinds.of(one.kind, game_.clock.year_of(game_.months()));
            List needs;
            for (const auto& [need, amount] : rules.demands)
                if (find(rules.parts, need) != nullptr) needs.push_back(name_of(need));
            for (const auto& [need, amount] : rules.bonus) needs.push_back(name_of(need));
            bonus.set(name_of(one.kind), std::move(needs));
        }
        return Dict{{"built", listed(counts, [](const auto& one) { return times_over(one.first, one.second); })},
                    {"room", game_.built.space_left(cell)},
                    {"bonus", std::move(bonus)}};
    });
    const auto small_of = [](const Args& args) {
        return args.has("small") ? std::optional(args.cell("small")) : std::nullopt;
    };
    api.question("bulldoze_quote", [this, told, small_of](const Args& args) -> Value {
        return told(clearing_quote(args.cell("cell"), only_of(args), small_of(args)));
    });

    api.action("build_station", [this](const Args& args) { return build_station(args.cell("cell"), ends_of(args)); });
    api.action("move_station", [this](const Args& args) {
        return move_station(args.cell("station"), args.cell("cell"), ends_of(args));
    });
    api.action("add_platform", [this](const Args& args) {
        return add_platform(args.cell("station"), args.cell("cell"), ends_of(args));
    });
    api.action("add_facility", [this](const Args& args) {
        return add_facility(args.cell("station"), named<Facility>(args.text("facility")), args.cell("cell"),
                            ends_of(args));
    });
    api.action("lay_track", [this](const Args& args) {
        return lay_track(args.cell("from"), args.cell("to"), wish_of(args));
    });
    api.action("bulldoze", [this, small_of](const Args& args) {
        return bulldoze(args.cell("cell"), only_of(args), small_of(args));
    });
}

}  // namespace rail
