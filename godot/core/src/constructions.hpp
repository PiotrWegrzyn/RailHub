// Everything built on a map, kept by cell, and the rules for building more: track, stations and their
// platforms, facilities beside stations, and buildings.
#pragma once

#include <array>
#include <deque>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <variant>
#include <vector>

#include "land.hpp"
#include "track_rules.hpp"

namespace rail {

using Ends = std::array<int, 2>;

// A piece of track inside one cell between two of its track points; it joins the pieces in the cells
// those points lead to (Grid::track_exit). A maglev guideway runs over the rails, which other trains
// run on under it, or on its own with no rails.
struct Track {
    Cell cell;
    Ends ends{};
    TrackWidth width = TrackWidth::SINGLE;
    TrackBed bed = TrackBed::GROUND;
    bool electric = false;
    bool maglev = false;
    Bridge bridge = Bridge::WOOD;
    bool rails = true;
    std::optional<TrackWidth> guideway;

    // The same piece with its ends in order and its guideway's width set, as every piece is kept.
    Track in_order() const;
    int other_end(int point) const { return ends[0] == point ? ends[1] : ends[0]; }
    bool ends_at(int point) const { return ends[0] == point || ends[1] == point; }
    bool operator==(const Track&) const = default;
};

// A piece's guideway as track of its own: what maglevs run on and are signalled by.
Track guideway_of(const Track& piece);

// Fills its whole cell; other track joins it only at the two ends of its own, which runs straight
// through. A station raised high enough has more platforms in cells beside it, each a Station with
// `main` the cell of the one it belongs to.
//
// On squares, where the railway lies on small squares of its own (Constructions::rails), a station is kept twice: on
// the railway as the small square trains stop in, and among the buildings as the station of the cell that square
// belongs to, which is what the rules know it by, with `stop` that small square.
struct Station {
    Cell cell;
    std::optional<Ends> ends;
    std::optional<Cell> main;
    std::optional<Cell> stop;
    bool operator==(const Station&) const = default;
};

// How many small squares of straight track a station has on each side of the one trains stop in, under its platform.
constexpr int PLATFORM_SQUARES = 3;

// A facility put up in a cell beside its station; an engine shed has track of its own through it.
struct Annex {
    Cell cell;
    Facility facility = Facility::ENGINE_SHED;
    Cell station;
    std::optional<Ends> ends;
    int level = 1;
    bool sand_tower = false;
    bool operator==(const Annex&) const = default;
};

struct Building {
    Cell cell;
    BuildingKind kind = BuildingKind::HOUSE;
    bool operator==(const Building&) const = default;
};

using Construction = std::variant<Track, Station, Annex, Building>;
Cell cell_of(const Construction& built);
Value as_value(const Construction& built);             // with its cell and "what" it is
Construction as_construction(Cell cell, const Value& read);

struct BuildingRules {
    std::array<bool, 3> relief{};  // by Relief
    bool by_water = false;
    int space = 1;  // how many sixths of a hexagon it takes, of SIXTHS
};
const BuildingRules& rules_of(BuildingKind kind);
// The tables count room in sixths of a hexagon.
constexpr int SIXTHS = 6;
// How many of a cell's places (Grid::places) a building takes: as many as it takes sixths, and every one where that
// is the whole hexagon.
int space_of(const Grid& grid, BuildingKind kind);
// Whether it takes half a hexagon, or a row of three places of a square: track must not run into what it stands on.
bool takes_half(BuildingKind kind);

// The half of a cell a building of half a cell stands on, and the way it lies there: "lying" on the
// upper or lower half or "standing" on the right or left one. Sixth i faces edge i of the cell. On a square it is a
// row of three of its places, lying along the north or south side or standing along the west or east one.
struct Half {
    std::string layout;
    std::vector<int> sixths;
};
// The halves no track leaving the cell by these points runs into.
std::vector<Half> clear_halves(const Grid& grid, const std::set<int>& points);
// On squares: the rows of three places none of which lies under the railway, a bit for each place that does.
std::vector<Half> clear_rows(const Grid& grid, unsigned under);
// Why nothing can be built on land the player has not bought.
const std::string& locked_words();

using Problem = std::optional<std::string>;

struct CannotBuild : std::runtime_error {
    using std::runtime_error::runtime_error;
};

class Constructions {
public:
    Constructions(const Land& land, const Value& start);
    Value start() const;

    const Land& land() const { return land_; }
    // The railway: track, the squares trains stop in and what else trains run on. On hexagons that is all kept here
    // with the buildings; on squares it is kept apart, on the grid of small squares (Land::rails), and takes room
    // among the buildings by the places its small squares are part of.
    Constructions& rails() { return rails_.held == nullptr ? *this : lying(); }
    const Constructions& rails() const { return rails_.held == nullptr ? *this : lying(); }
    // What the railway lies on, where it is kept apart: the buildings. Else this.
    Constructions& ground() { return ground_.at == nullptr ? *this : *ground_.at; }
    const Constructions& ground() const { return ground_.at == nullptr ? *this : *ground_.at; }
    bool apart() const { return rails_.held != nullptr || ground_.at != nullptr; }

    // Where the railway is kept apart: the places of a cell that lie under it, a bit for each, and the same as a list.
    unsigned under_rails(Cell cell) const { return under_rails_.empty() ? 0u : under_rails_[flat(cell)]; }
    std::vector<int> places_under(Cell cell) const;
    // Asked of the railway: the places something of it lies on, or would, by the cell they are part of.
    std::map<Cell, unsigned> footing(const Construction& one) const;
    // The small square trains stop in at a station, which is the station's own cell where the railway is not kept
    // apart, and the station a small square is the stop of.
    std::optional<Cell> stop_of(Cell station) const;
    std::optional<Cell> station_over(Cell stop) const;
    // Asked of a railway on small squares: the small square trains stop in at the station whose platform this one
    // lies under, which that one itself does too. Track runs only straight along a platform and joins it at its ends.
    std::optional<Cell> platform_at(Cell cell) const;
    // The small squares under the platform of a station whose trains stop in one, that one first.
    std::vector<Cell> platform_squares(Cell stop, Ends ends) const;

    // Each cell with something built in it, in the order the first thing there went up: rules that
    // go through all of the map go this way.
    const std::vector<Cell>& cells() const;
    const std::vector<Construction>& at(Cell cell) const;

    std::vector<Cell> stations() const { return {stations_.begin(), stations_.end()}; }
    std::vector<Cell> platforms(Cell station) const;  // without the station's own cell
    std::vector<Cell> station_cells(Cell station) const;
    // The station a cell belongs to, as the station itself or one of its platforms.
    std::optional<Cell> main_station(Cell cell) const;
    std::vector<Cell> every_station_cell() const;
    const Station* station_at(Cell cell) const;

    std::map<Facility, Cell> annexes(Cell station) const;
    std::vector<Annex> every_annex() const;
    const Annex* annex_at(Cell cell) const;
    const Annex* shed_at(Cell cell) const;
    std::optional<Cell> shed_of(Cell station) const;

    // Whether trains stop in the cell: a station, a platform or an engine shed.
    bool is_stop(Cell cell) const { return station_at(cell) != nullptr || shed_at(cell) != nullptr; }
    // The two track points a stop is joined by.
    Ends station_ends(Cell cell) const;
    Problem way_problem(Ends ends) const;

    std::vector<Track> track() const;
    std::vector<Track> track_at(Cell cell) const;
    const Track* track_between(Cell cell, int start, int end) const;
    std::set<int> track_points_at(Cell cell) const;
    bool electrified(Cell cell, std::optional<Ends> ends = std::nullopt) const;
    bool is_flyover(const Track& track) const;

    std::vector<Building> buildings_at(Cell cell) const;
    std::vector<Half> clear_halves(Cell cell) const {
        return under_rails_.empty() ? clear_halves(track_points_at(cell)) : clear_rows(land_.grid(), under_rails(cell));
    }
    // The halves of a cell that track leaving it by these points would not run into.
    std::vector<Half> clear_halves(const std::set<int>& points) const { return rail::clear_halves(land_.grid(), points); }

    // Room in a cell, of its places (Grid::places): on hexagons all its track takes as much as its widest piece, on
    // squares the places it runs through.
    int cell_space() const { return land_.grid().places(); }
    int space_of(BuildingKind kind) const { return rail::space_of(land_.grid(), kind); }
    int space_left(Cell cell) const;
    int track_room(Cell cell) const;
    int room_needed(const Construction& one) const;
    // About how much room new track so wide takes in a cell, wherever it runs there.
    int track_needs(Cell cell, TrackWidth width) const;
    std::optional<Cell> nearest_free(BuildingKind kind, Cell centre, int steps) const;

    // Why this cannot be built, or nothing when it can.
    Problem why_not(const Construction& one) const;
    // The same leaving aside the room already taken in its cell.
    Problem site_problem(const Construction& one) const;
    void build(const Construction& one);
    void remove(const Construction& one);
    // Something of what stands in a cell changed that is not kept here, such as a station's level.
    void touch(Cell cell);
    // Counts its versions on from those of what stood on another map, with nothing known of what changed.
    void go_on_from(const Constructions& before);

    // Goes up with everything built or removed, and with every change to the railway alone.
    int version() const { return version_; }
    int railway_version() const { return railway_version_; }
    // The cells something changed in since a version, or nothing if that is too far back to know.
    std::optional<std::set<Cell>> changed_since(int version) const { return since(built_log_, version_, version); }
    std::optional<std::set<Cell>> railway_changed_since(int version) const {
        return since(railway_log_, railway_version_, version);
    }
    // A change that a version came with: of a building, its kind and whether it went up (1) or down (-1).
    struct Change {
        int version = 0;
        Cell cell;
        std::optional<BuildingKind> kind;
        int count = 0;
    };
    // Every change since a version, one after another, or nothing if that is too far back to know.
    std::optional<std::vector<Change>> changes_since(int version) const;

private:
    using Log = std::deque<Change>;

    // The railway kept apart, copied whole with what it lies on.
    struct Apart {
        Apart() = default;
        Apart(const Apart& other);
        Apart(Apart&&) noexcept = default;
        std::unique_ptr<Constructions> held;
    };
    // What a railway kept apart lies on; a copy is told anew by what holds it.
    struct Under {
        Under() = default;
        Under(const Under&) {}
        Constructions* at = nullptr;
    };

    Constructions(const Land& land, const Value& start, Constructions* ground);
    Constructions& lying() const;
    // Something of the railway kept apart went up or came down: works out again what places it takes.
    void relaid(const Constructions& rails, const Construction& one);
    std::size_t flat(Cell cell) const { return static_cast<std::size_t>(land_.grid().flat(cell)); }
    void put(const Construction& one);
    void note(const Construction& one, int change);
    static void log(Log& kept, int version, Cell cell, std::size_t most, std::optional<BuildingKind> kind = {}, int count = 0);
    static bool reaches(const Log& kept, int now, int version);
    static std::optional<std::set<Cell>> since(const Log& kept, int now, int version);
    Problem track_problem(const Track& track) const;
    Problem building_problem(const Building& building) const;
    Problem bridge_problem(const Track& track) const;
    Problem bed_problem(Cell cell, TrackBed bed, Bridge bridge) const;
    bool by_water(Cell cell) const;

    const Land& land_;
    std::vector<std::vector<Construction>> cells_;
    // When the first thing standing in each cell now went up there.
    std::vector<std::uint64_t> began_;
    std::uint64_t clock_ = 0;
    mutable std::vector<Cell> in_order_;
    mutable int in_order_at_ = -1;

    std::set<Cell> stations_;
    std::map<Cell, std::set<Cell>> platforms_;
    std::map<Cell, std::map<Facility, Cell>> annexes_;
    std::map<Cell, int> track_;
    Apart rails_;
    Under ground_;
    std::map<Cell, Cell> platforms_over_;  // on a railway of small squares: each one under a platform, with its stop
    std::vector<std::uint16_t> under_rails_;
    int version_ = 0;
    int railway_version_ = 0;
    Log built_log_, railway_log_;
};

}  // namespace rail
