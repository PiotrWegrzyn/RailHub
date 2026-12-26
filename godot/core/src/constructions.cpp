#include "constructions.hpp"

#include <algorithm>
#include <bit>
#include <cmath>
#include <numbers>

#include "tables.hpp"

namespace rail {

namespace {

const char* const FROM = "constructions";

std::string lower_name(Relief relief) { return name_of(relief); }

Ends read_ends(const Value& read) {
    return {static_cast<int>(read[0].integer()), static_cast<int>(read[1].integer())};
}

std::optional<Ends> read_maybe_ends(const Value& read, const char* key) {
    const Value* held = read.find(key);
    return held == nullptr ? std::nullopt : std::optional(read_ends(*held));
}

Value as_ends(const Ends& ends) { return List{ends[0], ends[1]}; }
Value as_ends(const std::optional<Ends>& ends) { return ends ? as_ends(*ends) : Value(); }

template <class T, class... Args>
const T* first(const std::vector<Construction>& here, Args... fits) {
    for (const Construction& one : here)
        if (const T* found = std::get_if<T>(&one); found != nullptr && (fits(*found) && ...)) return found;
    return nullptr;
}

Problem on_site(const Ground& ground, const std::array<bool, 3>& relief, const std::string& name) {
    if (ground.terrain != Terrain::LAND) return "A " + name + " cannot be built on water";
    if (!relief[static_cast<std::size_t>(ground.relief)])
        return "A " + name + " cannot be built on " + lower_name(ground.relief);
    return std::nullopt;
}

std::array<bool, 3> read_relief(const Value& read) {
    std::array<bool, 3> found{};
    for (const Value& one : read.list()) found[static_cast<std::size_t>(named<Relief>(one.text()))] = true;
    return found;
}

const std::array<bool, 3>& station_relief() {
    static const auto found = read_relief(table(FROM, "STATION_RELIEF"));
    return found;
}

// Which way a track point lies from its cell's middle, in degrees round from edge 0.
double point_angle(const Grid& grid, int point) {
    const Point at = grid.track_points()[static_cast<std::size_t>(point)];
    const double angle = std::atan2(at.y, at.x) * 180 / std::numbers::pi;
    return std::fmod(angle + 360, 360);
}

// Whether track leaving at this angle runs into the half: past one of its sixths, not along the line
// the half is split by.
bool runs_into(const std::vector<int>& sixths, double angle) {
    const double width = 360.0 / SIXTHS;
    const double past = std::fmod(angle - width * sixths.front() + width / 2 + 720, 360);
    return past > 1e-6 && past < width * static_cast<double>(sixths.size()) - 1e-6;
}

int annex_space(Facility facility) {
    const Value* held = table(FROM, "ANNEX_SPACE").find(name_of(facility));
    return held == nullptr ? 0 : static_cast<int>(held->integer());
}

int in_places(const Grid& grid, int sixths) { return sixths == SIXTHS ? grid.places() : sixths; }

// Of what is not track. Where the railway lies on small squares of its own a station takes the places those are part
// of, as track does.
int room_of(const Grid& grid, const Construction& one) {
    if (const auto* annex = std::get_if<Annex>(&one)) return in_places(grid, annex_space(annex->facility));
    if (const auto* building = std::get_if<Building>(&one)) return space_of(grid, building->kind);
    return grid.finer() == nullptr ? grid.places() : 0;
}

std::size_t log_length(const char* name) { return static_cast<std::size_t>(table(FROM, name).integer()); }

}  // namespace

Track Track::in_order() const {
    Track found = *this;
    std::sort(found.ends.begin(), found.ends.end());
    if (!maglev)
        found.guideway.reset();
    else if (!guideway || !rails)
        found.guideway = width;
    return found;
}

Track guideway_of(const Track& piece) {
    Track found = piece;
    found.width = piece.guideway.value();
    found.electric = false;
    found.rails = false;
    return found.in_order();
}

Cell cell_of(const Construction& built) {
    return std::visit([](const auto& one) { return one.cell; }, built);
}

Value as_value(const Construction& built) {
    if (const auto* one = std::get_if<Track>(&built))
        return Dict{{"what", "track"},
                    {"cell", one->cell},
                    {"ends", as_ends(one->ends)},
                    {"width", name_of(one->width)},
                    {"bed", name_of(one->bed)},
                    {"electric", one->electric},
                    {"maglev", one->maglev},
                    {"bridge", name_of(one->bridge)},
                    {"rails", one->rails},
                    {"guideway", one->guideway ? Value(name_of(*one->guideway)) : Value()}};
    if (const auto* one = std::get_if<Station>(&built)) {
        Dict found{{"what", "station"},
                   {"cell", one->cell},
                   {"ends", as_ends(one->ends)},
                   {"main", one->main ? Value(*one->main) : Value()}};
        if (one->stop) found.set("stop", *one->stop);
        return found;
    }
    if (const auto* one = std::get_if<Annex>(&built))
        return Dict{{"what", "annex"},
                    {"cell", one->cell},
                    {"facility", name_of(one->facility)},
                    {"station", one->station},
                    {"ends", as_ends(one->ends)},
                    {"level", one->level},
                    {"sand_tower", one->sand_tower}};
    const auto& one = std::get<Building>(built);
    return Dict{{"what", "building"}, {"cell", one.cell}, {"kind", name_of(one.kind)}, {"space", rules_of(one.kind).space}};
}

Construction as_construction(Cell cell, const Value& read) {
    if (read.kind() == Value::Kind::TEXT) return Building{cell, named<BuildingKind>(read.text())};
    const std::string& what = read["what"].text();
    if (what == "building") return Building{cell, named<BuildingKind>(read["kind"].text())};
    if (what == "station") {
        const Value *main = read.find("main"), *stop = read.find("stop");
        return Station{cell, read_maybe_ends(read, "ends"), main == nullptr ? std::nullopt : std::optional(main->cell()),
                       stop == nullptr ? std::nullopt : std::optional(stop->cell())};
    }
    if (what == "annex")
        return Annex{cell,
                     named<Facility>(read["facility"].text()),
                     read["station"].cell(),
                     read_maybe_ends(read, "ends"),
                     static_cast<int>(read["level"].integer()),
                     read["sand_tower"].truth()};
    if (what != "track") throw Wrong("Nothing built is called " + what);
    Track track;
    track.cell = cell;
    track.ends = read_ends(read["ends"]);
    track.width = named<TrackWidth>(read["width"].text());
    if (const Value* held = read.find("bed")) track.bed = named<TrackBed>(held->text());
    if (const Value* held = read.find("electric")) track.electric = held->truth();
    if (const Value* held = read.find("maglev")) track.maglev = held->truth();
    if (const Value* held = read.find("bridge")) track.bridge = named<Bridge>(held->text());
    if (const Value* held = read.find("rails")) track.rails = held->truth();
    if (const Value* held = read.find("guideway")) track.guideway = named<TrackWidth>(held->text());
    return track.in_order();
}

const BuildingRules& rules_of(BuildingKind kind) {
    static const auto all = [] {
        std::vector<BuildingRules> found;
        const Value& read = table(FROM, "BUILDING_RULES");
        for (const BuildingKind one : all_of<BuildingKind>()) {
            const Value& rules = read[name_of(one)];
            found.push_back({read_relief(rules["relief"]), rules["by_water"].truth(),
                             static_cast<int>(rules["space"].integer())});
        }
        return found;
    }();
    return all[static_cast<std::size_t>(kind)];
}

int space_of(const Grid& grid, BuildingKind kind) { return in_places(grid, rules_of(kind).space); }

bool takes_half(BuildingKind kind) { return rules_of(kind).space == SIXTHS / 2; }

std::vector<Half> clear_halves(const Grid& grid, const std::set<int>& points) {
    static const auto halves = [] {
        std::vector<Half> found;
        for (const auto& [layout, both] : table(FROM, "HALVES").dict())
            for (const Value& half : both.list()) {
                const Ints read = half.ints();
                found.push_back({layout, {read.begin(), read.end()}});
            }
        return found;
    }();
    if (const std::vector<Grid::Run> rows = grid.runs_of(SIXTHS / 2); !rows.empty()) {
        const std::vector<int> under = grid.places_under(points);
        std::vector<Half> found;
        for (const Grid::Run& row : rows)
            if (std::ranges::none_of(row.places, [&](int place) { return std::ranges::find(under, place) != under.end(); }))
                found.push_back({row.layout, row.places});
        return found;
    }
    std::vector<Half> found;
    for (const Half& half : halves)
        if (std::none_of(points.begin(), points.end(),
                         [&](int point) { return runs_into(half.sixths, point_angle(grid, point)); }))
            found.push_back(half);
    return found;
}

std::vector<Half> clear_rows(const Grid& grid, unsigned under) {
    std::vector<Half> found;
    for (const Grid::Run& row : grid.runs_of(SIXTHS / 2))
        if (std::ranges::none_of(row.places, [&](int place) { return under >> place & 1; })) found.push_back({row.layout, row.places});
    return found;
}

const std::string& locked_words() { return table(FROM, "LOCKED").text(); }

Constructions::Apart::Apart(const Apart& other) : held(other.held == nullptr ? nullptr : new Constructions(*other.held)) {}

Constructions::Constructions(const Land& land, const Value& start) : Constructions(land, start, nullptr) {}

Constructions::Constructions(const Land& land, const Value& start, Constructions* ground)
    : land_(land),
      cells_(static_cast<std::size_t>(land.grid().count())),
      began_(static_cast<std::size_t>(land.grid().count())) {
    ground_.at = ground;
    for (const Value& here : start["cells"].list()) {
        const Cell cell = {static_cast<int>(here[0].integer()), static_cast<int>(here[1].integer())};
        for (const Value& one : here[2].list()) put(as_construction(cell, one));
    }
    if (ground != nullptr || &land.rails() == &land) return;
    static const Value none = Dict{{"cells", List{}}};
    const Value* kept = start.find("rails");
    under_rails_.assign(cells_.size(), 0);
    rails_.held.reset(new Constructions(land.rails(), kept == nullptr ? none : *kept, this));
}

Constructions& Constructions::lying() const {
    rails_.held->ground_.at = const_cast<Constructions*>(this);
    return *rails_.held;
}

std::vector<int> Constructions::places_under(Cell cell) const {
    std::vector<int> found;
    for (unsigned under = under_rails(cell); under != 0; under &= under - 1) found.push_back(std::countr_zero(under));
    return found;
}

std::map<Cell, unsigned> Constructions::footing(const Construction& one) const {
    const Grid& grid = land_.grid();
    std::map<Cell, unsigned> found;
    if (grid.fine() == 1) return found;
    const auto take = [&](Cell cell) {
        if (!grid.contains(cell)) return;
        if (const int place = grid.place_of(cell); place >= 0) found[grid.home(cell)] |= 1u << place;
    };
    if (const auto* track = std::get_if<Track>(&one)) {
        take(track->cell);
        for (const int end : track->ends)
            for (const Cell flank : grid.track_flanks(track->cell, end)) take(flank);
        // Four tracks abreast are two small squares wide: the one they run through and the one north or west of it.
        if (track->width == TrackWidth::QUADRUPLE && track->ends[0] % 2 == 0 && grid.opposite(track->ends[0]) == track->ends[1])
            take(track->ends[0] == 0 ? Cell{track->cell.row - 1, track->cell.col} : Cell{track->cell.row, track->cell.col - 1});
    } else if (const auto* station = std::get_if<Station>(&one)) {
        // The small squares under its platform and those beside them, where the platform and the station stand.
        const Ends ends = station->ends.value_or(Ends{0, grid.track_point_count() / 2});
        const Cell along = grid.track_exit(station->cell, ends[0]).cell;
        const int down = along.row - station->cell.row, across = along.col - station->cell.col;
        for (const Cell cell : platform_squares(station->cell, ends)) {
            take(cell);
            for (const int side : {-1, 1}) {
                take({cell.row - across * side, cell.col + down * side});
                if (down != 0 && across != 0) {
                    take({cell.row + down * side, cell.col});
                    take({cell.row, cell.col + across * side});
                }
            }
        }
    }
    return found;
}

std::vector<Cell> Constructions::platform_squares(Cell stop, Ends ends) const {
    std::vector<Cell> found = {stop};
    for (const int end : ends) {
        Cell at = stop;
        for (int i = 0; i < PLATFORM_SQUARES; ++i) found.push_back(at = land_.grid().track_exit(at, end).cell);
    }
    return found;
}

std::optional<Cell> Constructions::platform_at(Cell cell) const {
    const auto found = platforms_over_.find(cell);
    return found == platforms_over_.end() ? std::nullopt : std::optional(found->second);
}

void Constructions::relaid(const Constructions& rails, const Construction& one) {
    const int fine = rails.land_.grid().fine(), reach = PLATFORM_SQUARES + 1;
    for (const auto& [home, taken] : rails.footing(one)) {
        if (!land_.grid().contains(home)) continue;
        unsigned found = 0;
        for (int row = home.row * fine - reach; row < (home.row + 1) * fine + reach; ++row)
            for (int col = home.col * fine - reach; col < (home.col + 1) * fine + reach; ++col)
                for (const Construction& each : rails.at({row, col})) {
                    const std::map<Cell, unsigned> under = rails.footing(each);
                    if (const auto here = under.find(home); here != under.end()) found |= here->second;
                }
        under_rails_[flat(home)] = static_cast<std::uint16_t>(found);
    }
    // Whoever watches the buildings' own versions learns of the railway's changes too.
    static const std::size_t railway_most = log_length("RAILWAY_LOG");
    const Cell home = rails.land_.grid().home(cell_of(one));
    if (!land_.grid().contains(home)) return;
    touch(home);
    log(railway_log_, ++railway_version_, home, railway_most);
}

std::optional<Cell> Constructions::stop_of(Cell station) const {
    const Station* found = ground().station_at(station);
    if (found == nullptr) return std::nullopt;
    return found->stop.value_or(station);
}

std::optional<Cell> Constructions::station_over(Cell stop) const {
    const Constructions& railway = ground().rails();
    if (railway.station_at(stop) == nullptr) return std::nullopt;
    return railway.land_.grid().home(stop);
}

Value Constructions::start() const {
    List found;
    for (const Cell cell : cells()) {
        List here;
        for (const Construction& one : at(cell)) {
            if (const auto* building = std::get_if<Building>(&one))
                here.emplace_back(name_of(building->kind));
            else
                here.push_back(as_value(one));
        }
        found.push_back(List{cell.row, cell.col, std::move(here)});
    }
    Dict kept{{"cells", std::move(found)}};
    if (rails_.held != nullptr) kept.set("rails", rails_.held->start());
    return kept;
}

const std::vector<Cell>& Constructions::cells() const {
    if (in_order_at_ != version_) {
        in_order_.clear();
        for (std::size_t i = 0; i < cells_.size(); ++i)
            if (!cells_[i].empty()) in_order_.push_back(land_.grid().cell(static_cast<int>(i)));
        std::sort(in_order_.begin(), in_order_.end(),
                  [this](Cell a, Cell b) { return began_[flat(a)] < began_[flat(b)]; });
        in_order_at_ = version_;
    }
    return in_order_;
}

const std::vector<Construction>& Constructions::at(Cell cell) const {
    static const std::vector<Construction> none;
    return land_.grid().contains(cell) ? cells_[flat(cell)] : none;
}

std::vector<Cell> Constructions::platforms(Cell station) const {
    const auto found = platforms_.find(station);
    if (found == platforms_.end()) return {};
    return {found->second.begin(), found->second.end()};
}

std::vector<Cell> Constructions::station_cells(Cell station) const {
    std::vector<Cell> found = {station};
    for (const Cell one : platforms(station)) found.push_back(one);
    return found;
}

const Station* Constructions::station_at(Cell cell) const { return first<Station>(at(cell)); }

std::optional<Cell> Constructions::main_station(Cell cell) const {
    const Station* station = station_at(cell);
    if (station == nullptr) return std::nullopt;
    return station->main.value_or(station->cell);
}

std::vector<Cell> Constructions::every_station_cell() const {
    std::set<Cell> found = stations_;
    for (const auto& [main, added] : platforms_) found.insert(added.begin(), added.end());
    return {found.begin(), found.end()};
}

std::map<Facility, Cell> Constructions::annexes(Cell station) const {
    const auto found = annexes_.find(station);
    return found == annexes_.end() ? std::map<Facility, Cell>() : found->second;
}

const Annex* Constructions::annex_at(Cell cell) const { return first<Annex>(at(cell)); }

std::vector<Annex> Constructions::every_annex() const {
    std::vector<Annex> found;
    for (const auto& [station, kinds] : annexes_)
        for (const auto& [facility, cell] : kinds)
            if (const Annex* annex = annex_at(cell)) found.push_back(*annex);
    std::stable_sort(found.begin(), found.end(), [](const Annex& a, const Annex& b) { return a.cell < b.cell; });
    return found;
}

const Annex* Constructions::shed_at(Cell cell) const {
    return first<Annex>(at(cell), [](const Annex& one) { return one.facility == Facility::ENGINE_SHED; });
}

std::optional<Cell> Constructions::shed_of(Cell station) const {
    const auto kinds = annexes_.find(station);
    if (kinds == annexes_.end()) return std::nullopt;
    const auto found = kinds->second.find(Facility::ENGINE_SHED);
    return found == kinds->second.end() ? std::nullopt : std::optional(found->second);
}

Ends Constructions::station_ends(Cell cell) const {
    std::optional<Ends> ends;
    if (const Station* station = station_at(cell))
        ends = station->ends;
    else if (const Annex* shed = shed_at(cell))
        ends = shed->ends;
    else
        throw Wrong("There is no station at " + Value(cell).json());
    return ends.value_or(Ends{0, land_.grid().track_point_count() / 2});
}

Problem Constructions::way_problem(Ends ends) const {
    const Grid& grid = land_.grid();
    if (!grid.is_track_end(ends[0]) || !grid.is_track_end(ends[1]))
        return "A station's track runs across edges, or straight up and down through corners";
    if (grid.opposite(ends[0]) != ends[1])
        return "A station's track runs straight through it, between opposite sides";
    return std::nullopt;
}

std::vector<Track> Constructions::track() const {
    std::vector<Track> found;
    for (const auto& [cell, pieces] : track_)
        for (const Track& piece : track_at(cell)) found.push_back(piece);
    return found;
}

std::vector<Track> Constructions::track_at(Cell cell) const {
    std::vector<Track> found;
    for (const Construction& one : at(cell))
        if (const auto* track = std::get_if<Track>(&one)) found.push_back(*track);
    return found;
}

const Track* Constructions::track_between(Cell cell, int start, int end) const {
    const Ends wanted = {std::min(start, end), std::max(start, end)};
    return first<Track>(at(cell), [&](const Track& one) { return one.ends == wanted; });
}

std::set<int> Constructions::track_points_at(Cell cell) const {
    std::set<int> found;
    for (const Track& piece : track_at(cell)) found.insert(piece.ends.begin(), piece.ends.end());
    return found;
}

bool Constructions::electrified(Cell cell, std::optional<Ends> ends) const {
    if (ends) {
        const Track* piece = track_between(cell, (*ends)[0], (*ends)[1]);
        return piece != nullptr && piece->electric;
    }
    const std::vector<Track> pieces = track_at(cell);
    return !pieces.empty() &&
           std::all_of(pieces.begin(), pieces.end(), [](const Track& piece) { return piece.electric; });
}

bool Constructions::is_flyover(const Track& track) const {
    return track.bed == TrackBed::BRIDGE && land_.terrain_at(track.cell) == Terrain::LAND;
}

std::vector<Building> Constructions::buildings_at(Cell cell) const {
    std::vector<Building> found;
    for (const Construction& one : at(cell))
        if (const auto* building = std::get_if<Building>(&one)) found.push_back(*building);
    return found;
}

int Constructions::track_room(Cell cell) const {
    if (!under_rails_.empty()) return std::popcount(under_rails(cell));
    int widest = 0;
    std::set<int> points;
    for (const Construction& one : at(cell))
        if (const auto* track = std::get_if<Track>(&one)) {
            widest = std::max(widest, static_cast<int>(track->width));
            points.insert(track->ends.begin(), track->ends.end());
        }
    return widest == 0 ? 0 : land_.grid().track_places(widest, points);
}

int Constructions::space_left(Cell cell) const {
    int left = cell_space() - track_room(cell);
    for (const Construction& one : at(cell))
        if (!std::holds_alternative<Track>(one)) left -= room_of(land_.grid(), one);
    return left;
}

int Constructions::room_needed(const Construction& one) const {
    if (const auto* track = std::get_if<Track>(&one)) {
        int widest = static_cast<int>(track->width);
        std::set<int> points(track->ends.begin(), track->ends.end());
        for (const Track& piece : track_at(track->cell)) {
            widest = std::max(widest, static_cast<int>(piece.width));
            points.insert(piece.ends.begin(), piece.ends.end());
        }
        return std::max(0, land_.grid().track_places(widest, points) - track_room(track->cell));
    }
    return room_of(land_.grid(), one);
}

int Constructions::track_needs(Cell cell, TrackWidth width) const {
    const Grid& grid = land_.grid();
    const int room = track_room(cell);
    if (room == 0) return grid.track_places(static_cast<int>(width), {0, grid.opposite(0)});
    return std::max({0, grid.track_places(static_cast<int>(width), {}) - room, grid.places_under({0}).empty() ? 0 : 1});
}

std::optional<Cell> Constructions::nearest_free(BuildingKind kind, Cell centre, int steps) const {
    for (const Near& near : land_.grid().within(centre, steps))
        if (!why_not(Building{near.cell, kind})) return near.cell;
    return std::nullopt;
}

Problem Constructions::why_not(const Construction& one) const {
    if (Problem problem = site_problem(one)) return problem;
    const int needed = room_needed(one), left = space_left(cell_of(one));
    if (needed > left)
        return "Not enough room: needs " + std::to_string(needed) + ", " + std::to_string(left) + " left";
    return std::nullopt;
}

Problem Constructions::site_problem(const Construction& one) const {
    const Cell cell = cell_of(one);
    if (!land_.grid().contains(cell)) return "That is off the map";
    if (land_.is_locked(cell)) return locked_words();
    if (const auto* track = std::get_if<Track>(&one)) return track_problem(track->in_order());
    if (const auto* building = std::get_if<Building>(&one)) return building_problem(*building);
    const auto* station = std::get_if<Station>(&one);
    if (Problem problem = on_site(land_.ground(cell), station_relief(), station ? "station" : "facility")) return problem;
    return station && station->ends ? way_problem(*station->ends) : std::nullopt;
}

Problem Constructions::building_problem(const Building& building) const {
    const BuildingRules& rules = rules_of(building.kind);
    const std::string name = name_of(building.kind);
    if (Problem problem = on_site(land_.ground(building.cell), rules.relief, name)) return problem;
    if (rules.by_water && !by_water(building.cell)) return "A " + name + " needs water next to it";
    if (takes_half(building.kind) && clear_halves(building.cell).empty())
        return land_.grid().runs_of(SIXTHS / 2).empty() ? "A " + name + " takes half a cell, and track runs into every half of this one"
                                                         : "A " + name + " takes a row of three places, and track runs into every row of this cell";
    return std::nullopt;
}

bool Constructions::by_water(Cell cell) const {
    const std::vector<Cell> around = land_.grid().around(cell);
    return std::any_of(around.begin(), around.end(),
                       [this](Cell near) { return land_.terrain_at(near) != Terrain::LAND; });
}

Problem Constructions::track_problem(const Track& track) const {
    const Grid& grid = land_.grid();
    const int count = grid.track_point_count();
    const auto [start, end] = track.ends;
    if (!(0 <= start && start < end && end < count))
        return "Track joins two different track points, numbered 0 to " + std::to_string(count - 1);
    if (!grid.is_track_end(start) || !grid.is_track_end(end))
        return "Track runs across edges, or straight up and down through corners";
    static const double most = table(FROM, "MAX_TURN_DEG").real(), slack = table(FROM, "TURN_SLACK_DEG").real();
    if (grid.track_turn(start, end) > most + slack)
        return "Track can turn at most " + std::to_string(static_cast<int>(most)) + " degrees in one cell";
    if (Problem problem = bed_problem(track.cell, track.bed, track.bridge)) return problem;
    if (track.bed == TrackBed::BRIDGE)
        if (Problem problem = bridge_problem(track)) return problem;
    for (const Track& piece : track_at(track.cell))
        if (is_flyover(piece) && (piece.ends_at(start) || piece.ends_at(end)))
            return "Track cannot join a flyover inside its cell";
    for (const int point : track.ends) {
        const Cell beyond = grid.track_exit(track.cell, point).cell;
        if (!grid.contains(beyond)) return "Track cannot run off the map";
        if (land_.is_locked(beyond)) return locked_words();
        for (const Cell side : grid.track_flanks(track.cell, point))
            if (bed_problem(side, track.bed, track.bridge))
                return "Track through a corner needs the cells on both sides to take it";
    }
    if (track_between(track.cell, start, end) != nullptr) return "There is track between those points already";
    if (const std::optional<Cell> stop = platform_at(track.cell)) {
        if (*stop == track.cell) return "A station's trains stop here";
        if (track.ends != station_ends(*stop)) return "Track runs straight along a station's platform and joins it at its ends";
    }
    return std::nullopt;
}

Problem Constructions::bridge_problem(const Track& track) const {
    const BridgeKind& kind = bridge_kind(track.bridge);
    if (!carries(track.bridge, static_cast<int>(track.width), track.electric, track.maglev)) {
        if (static_cast<int>(track.width) > kind.tracks)
            return "A " + kind.name + " bridge carries at most " +
                   (kind.tracks == 1 ? "one track" : std::to_string(kind.tracks) + " tracks");
        return "A " + kind.name + " bridge can't take a " + (track.maglev ? "maglev guideway" : "overhead wires");
    }
    if (!is_flyover(track)) return std::nullopt;
    const std::vector<Track> under = track_at(track.cell);
    if (under.empty() || is_stop(track.cell)) return "A flyover goes over track";
    for (const Track& piece : under)
        if (piece.ends_at(track.ends[0]) || piece.ends_at(track.ends[1]))
            return "A flyover crosses the track under it without joining it";
    for (const Track& piece : under)
        if (is_flyover(piece)) return "There is a flyover here already";
    return std::nullopt;
}

Problem Constructions::bed_problem(Cell cell, TrackBed bed, Bridge bridge) const {
    if (!land_.grid().contains(cell)) return "That is off the map";
    if (land_.is_locked(cell)) return locked_words();
    const Ground ground = land_.ground(cell);
    if (track_rules_for(ground, bed, bridge).can_build) return std::nullopt;
    if (bed == TrackBed::BRIDGE) {
        if (ground.terrain == Terrain::LAND && !bridge_kind(bridge).over_track)
            return "A " + bridge_kind(bridge).name + " bridge goes only over rivers and lakes";
        return "Bridges go over rivers, lakes and track";
    }
    if (bed == TrackBed::TUNNEL) return "Tunnels go through mountains";
    if (ground.terrain == Terrain::SEA) return "Track cannot be laid in the sea";
    if (ground.terrain != Terrain::LAND) return "Track over water needs a bridge";
    return "Track through mountains needs a tunnel";
}

void Constructions::build(const Construction& one) {
    if (const Problem problem = why_not(one)) throw CannotBuild(*problem);
    put(one);
}

void Constructions::put(const Construction& one) {
    const Cell cell = cell_of(one);
    std::vector<Construction>& here = cells_[flat(cell)];
    if (here.empty()) began_[flat(cell)] = ++clock_;
    if (const auto* track = std::get_if<Track>(&one))
        here.emplace_back(track->in_order());
    else
        here.push_back(one);
    note(here.back(), 1);
}

void Constructions::remove(const Construction& one) {
    const Cell cell = cell_of(one);
    std::vector<Construction>& here = cells_[flat(cell)];
    const auto found = std::find(here.begin(), here.end(), one);
    if (found == here.end()) throw Wrong("That is not built: " + as_value(one).json());
    const Construction gone = *found;
    here.erase(found);
    note(gone, -1);
}

void Constructions::touch(Cell cell) {
    static const std::size_t most = log_length("BUILT_LOG");
    log(built_log_, ++version_, cell, most);
}

void Constructions::go_on_from(const Constructions& before) {
    version_ = before.version_ + 1;
    railway_version_ = before.railway_version_ + 1;
    built_log_.clear();
    railway_log_.clear();
    in_order_at_ = -1;
    if (rails_.held != nullptr && before.rails_.held != nullptr) rails_.held->go_on_from(*before.rails_.held);
}

void Constructions::log(Log& kept, int version, Cell cell, std::size_t most, std::optional<BuildingKind> kind, int count) {
    kept.push_back({version, cell, kind, count});
    if (kept.size() > most) kept.pop_front();
}

bool Constructions::reaches(const Log& kept, int now, int version) {
    if (version == now) return true;
    return version >= 0 && !kept.empty() && kept.front().version <= version + 1 && kept.back().version == now;
}

std::optional<std::set<Cell>> Constructions::since(const Log& kept, int now, int version) {
    if (!reaches(kept, now, version)) return std::nullopt;
    std::set<Cell> found;
    for (const Change& one : kept)
        if (one.version > version) found.insert(one.cell);
    return found;
}

std::optional<std::vector<Constructions::Change>> Constructions::changes_since(int version) const {
    if (!reaches(built_log_, version_, version)) return std::nullopt;
    std::vector<Change> found;
    std::ranges::copy_if(built_log_, std::back_inserter(found), [&](const Change& one) { return one.version > version; });
    return found;
}

void Constructions::note(const Construction& one, int change) {
    static const std::size_t built_most = log_length("BUILT_LOG"), railway_most = log_length("RAILWAY_LOG");
    const Cell cell = cell_of(one);
    const auto* building = std::get_if<Building>(&one);
    log(built_log_, ++version_, cell, built_most, building == nullptr ? std::nullopt : std::optional(building->kind), change);
    if (const auto* station = std::get_if<Station>(&one)) {
        if (land_.grid().fine() > 1)
            for (const Cell under : platform_squares(cell, station->ends.value_or(Ends{0, land_.grid().track_point_count() / 2}))) {
                if (change > 0)
                    platforms_over_[under] = cell;
                else
                    platforms_over_.erase(under);
            }
        if (!station->main) {
            if (change > 0)
                stations_.insert(cell);
            else
                stations_.erase(cell);
        } else {
            std::set<Cell>& added = platforms_[*station->main];
            if (change > 0)
                added.insert(cell);
            else
                added.erase(cell);
            if (added.empty()) platforms_.erase(*station->main);
        }
    } else if (const auto* annex = std::get_if<Annex>(&one)) {
        std::map<Facility, Cell>& kinds = annexes_[annex->station];
        if (change > 0)
            kinds[annex->facility] = cell;
        else
            kinds.erase(annex->facility);
        if (kinds.empty()) annexes_.erase(annex->station);
        if (annex->facility != Facility::ENGINE_SHED) return;
    } else if (std::holds_alternative<Track>(one)) {
        if ((track_[cell] += change) <= 0) track_.erase(cell);
    } else {
        return;
    }
    log(railway_log_, ++railway_version_, cell, railway_most);
    if (ground_.at != nullptr) ground_.at->relaid(*this, one);
}

}  // namespace rail
