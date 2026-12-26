#include "crossings.hpp"

#include <algorithm>
#include <array>
#include <map>
#include <numbers>
#include <tuple>

#include "../tables.hpp"
#include "noise.hpp"
#include "things.hpp"

namespace rail::streets {

namespace {

struct Rules {
    Rules() {
        const Value& read = table("streets", "crossings");
        for (const auto& [age, look] : read["LOOKS"].dict()) looks[std::stoi(age)] = look.text();
        for (const auto& [age, made] : read["PAVINGS"].dict()) pavings[std::stoi(age)] = static_cast<int>(made.integer());
        for (const auto& [surface, half] : read["HALVES"].dict())
            halves[static_cast<std::size_t>(std::stoi(surface))] = half.real();
        crossed_from = static_cast<int>(read["CROSSED_FROM"].integer());
        closed_at = read["CLOSED_AT"].real();
        hut_along = read["HUT_ALONG"].real();
        hut_aside = read["HUT_ASIDE"].real();
        room = read["ROOM_IN_ROAD"].real();
        metres = table("streets", "lit_scene")["CELL_METRES"].real();
        hut_way = 45.0 + table("streets", "layouts")["HEX_TURN"].real();
    }

    double half(Surface surface) const { return halves[static_cast<std::size_t>(surface)]; }

    std::map<int, std::string> looks;       // what closes a paved road in each age
    int crossed_from = 0;                   // the first age a dirt track has its cross in
    std::map<int, int> pavings;             // what lies between the rails in each age
    std::array<double, SURFACES> halves{};  // and how far either side of the middle of each kind of road, in metres
    // How far from the middle of the outermost track a road is closed, and how far from there along the road and along
    // the track the hut of who minds it stands, in metres.
    double closed_at = 0.0, hut_along = 0.0, hut_aside = 0.0;
    double hut_way = 0.0;  // the way it is turned for a viewer in the south, in degrees
    double room = 0.0;     // track wider than this, out from its middle in metres, takes up all of a road it runs along
    double metres = 0.0;   // to a cell
};

const Rules& rules() {
    static const Rules found;
    return found;
}

constexpr int SLEEPERS = 0;

Point unit(double way) {
    const double turn = way * std::numbers::pi / 180;
    return {std::cos(turn), std::sin(turn)};
}

Point middle_of(const Hexes& hexes, int edge) {
    const int cell = Hexes::first_of(edge), side = Hexes::side_of(edge);
    const Point a = Hexes::point(hexes.key(hexes.corner(cell, side)));
    const Point b = Hexes::point(hexes.key(hexes.corner(cell, side + 1)));
    return {(a.x + b.x) / 2, (a.y + b.y) / 2};
}

}  // namespace

Crossings::Crossings(const Hexes& hexes, const Grid& grid, const std::vector<Leaving>& leaving,
                     const std::vector<Surface>& surfaces, int age)
    : hexes_(hexes), grid_(grid), age_(age) {
    if (rules().pavings.contains(age)) lay(leaving, surfaces);
}

// What a road crossing track where that leaves a cell lays between the rails: from how far back from there to how
// far, in metres, and for what surface; nothing where no road does.
std::optional<Crossings::Paved> Crossings::paved(const Leaving& one, const std::vector<Surface>& surfaces) const {
    const auto surface_of = [&](int edge) { return edge == NONE ? NO_ROAD : surfaces[static_cast<std::size_t>(edge)]; };
    const int side = one.point / 2;
    if (one.point % 2 == 0) {
        const int edge = hexes_.edge(one.cell, side);
        if (surface_of(edge) == NO_ROAD) return std::nullopt;
        return Paved{edge, surface_of(edge), 0.0, rules().half(surface_of(edge))};
    }
    // Leaving by a corner it runs on to the middle of the side between the two cells beyond, along the road there if there
    // is one, and passes whatever meets at the corner.
    const int edge = hexes_.away(one.cell, side);
    Surface widest = surface_of(edge);
    for (const int beside : {side, (side + 1) % SIDES}) {
        const Surface other = surface_of(hexes_.edge(one.cell, beside));
        if (other != NO_ROAD && (widest == NO_ROAD || rules().half(other) > rules().half(widest))) widest = other;
    }
    if (widest == NO_ROAD) return std::nullopt;
    const double half = rules().half(widest) * 2 / std::sqrt(3.0), corner = HEX_RADIUS / 2 * rules().metres;
    if (surface_of(edge) == NO_ROAD) return Paved{NONE, widest, corner - half, corner + half};
    return Paved{edge, surface_of(edge), 0.0, corner + half};
}

void Crossings::lay(const std::vector<Leaving>& leaving, const std::vector<Surface>& surfaces) {
    // What lies between the rails of all track that leaves a cell by the same point, as far out as the widest of it.
    struct Half {
        Paved road;
        double spread = 0.0;
    };
    std::map<std::pair<int, int>, Half> halves;
    std::vector<const Leaving*> too_wide;
    for (const Leaving& one : leaving) {
        const auto road = paved(one, surfaces);
        if (!road) continue;
        const bool along = one.point % 2 == 1;
        if (along && one.spread * rules().metres > rules().room) {
            too_wide.push_back(&one);
            continue;
        }
        Half& half = halves.try_emplace({one.cell, one.point}, Half{*road}).first->second;
        half.spread = std::max(half.spread, one.spread);
        if (road->edge == NONE) continue;

        // Of track across a road and track along it as wide the one across has its say.
        Crossing& crossing = all_.try_emplace(road->edge, Crossing{-1.0, 0.0, along, road->surface}).first->second;
        if (one.spread > crossing.spread || (one.spread == crossing.spread && crossing.along && !along))
            crossing = {one.spread, 30.0 * one.point, along, road->surface};
    }
    // Where narrower track has something between its rails, track that takes up all of the road has it too.
    for (const Leaving* one : too_wide)
        if (const auto found = halves.find({one->cell, one->point}); found != halves.end())
            found->second.spread = std::max(found->second.spread, one->spread);

    // From how far before a spot to how far past it, in metres, and the cell it belongs to.
    struct Strip {
        int cell = NONE;
        Planks planks;
        double from = 0.0, to = 0.0;
    };
    // Track running on into the next cell crosses the road there too, from the other side: one strip for both if it is as
    // wide. By the road and whether the track runs along it, or by the cell and the point where it only passes a corner.
    std::map<std::tuple<int, int, int, double>, Strip> strips;
    for (const auto& [leaves, half] : halves) {
        const auto& [cell, point] = leaves;
        const auto& [road, spread] = half;
        const double way = 30.0 * point;
        const bool forward = way < 180;
        const double from = forward ? -road.far : road.near, to = forward ? -road.near : road.far;
        const auto place = road.edge == NONE ? std::tuple{NONE, cell, point, spread} : std::tuple{road.edge, point % 2, 0, spread};
        const auto [found, fresh] = strips.try_emplace(place);
        Strip& strip = found->second;
        if (fresh) {
            const Point step = grid_.track_steps()[static_cast<std::size_t>(point)], middle = grid_.centre(grid_.cell(cell));
            const int made = road.surface == DIRT ? SLEEPERS : rules().pavings.at(age_);
            strip = {road.edge == NONE ? cell : Hexes::first_of(road.edge),
                     {{middle.x + step.x / 2, middle.y + step.y / 2}, forward ? way : way - 180, spread, 0.0, made}, from, to};
        }
        strip.from = std::min(strip.from, from);
        strip.to = std::max(strip.to, to);
    }
    for (auto& [place, strip] : strips) {
        const Point ahead = unit(strip.planks.way);
        const double middle = (strip.from + strip.to) / 2 / rules().metres;
        strip.planks.at = {strip.planks.at.x + ahead.x * middle, strip.planks.at.y + ahead.y * middle};
        strip.planks.reach = (strip.to - strip.from) / 2 / rules().metres;
        planks_[strip.cell].push_back(strip.planks);
    }
}

const Crossing* Crossings::at(int edge) const {
    const auto found = all_.find(edge);
    return found == all_.end() ? nullptr : &found->second;
}

const std::vector<Planks>& Crossings::planks(int cell) const {
    static const std::vector<Planks> none;
    const auto found = planks_.find(cell);
    return found == planks_.end() ? none : found->second;
}

// What closes a road, if anything does.
const std::string* Crossings::look(Surface surface) const {
    static const std::string CROSS = "cross";
    if (surface == DIRT) return age_ >= rules().crossed_from ? &CROSS : nullptr;
    const auto found = rules().looks.find(age_);
    return found == rules().looks.end() ? nullptr : &found->second;
}

double Crossings::closed(int edge) const {
    const Crossing* crossing = at(edge);
    if (crossing == nullptr || crossing->along || crossing->surface == DIRT || look(crossing->surface) == nullptr) return 0.0;
    return crossing->spread * rules().metres + rules().closed_at;
}

std::vector<Closure> Crossings::closures(int edge, double viewer) const {
    const Crossing* crossing = at(edge);
    const std::string* closes = crossing == nullptr || crossing->along ? nullptr : look(crossing->surface);
    if (closes == nullptr) return {};
    const Point middle = middle_of(hexes_, edge);
    // One keeper minds the next crossing too, by a wire: a hut stands at about every other one.
    const bool minded = table_hash(std::llround(middle.x * 4), std::llround(middle.y / (HEX_RADIUS / 4)), 671) < 0.5;
    std::vector<Closure> found;
    for (const double turn : {90.0, -90.0}) {
        const double away = std::fmod(crossing->way + turn + 360, 360);
        const Point out = unit(away);
        double far = crossing->spread + rules().closed_at / rules().metres;
        found.push_back({things().crossings.at(*closes), {middle.x + out.x * far, middle.y + out.y * far}, away, false});
        const double nearer = std::cos((away - viewer) * std::numbers::pi / 180);
        if (crossing->surface == DIRT || nearer < 1e-6 || !minded) continue;
        far += rules().hut_along / rules().metres;
        // To the left of the road as it runs away from the track, as signals stand on its right.
        const double aside = rules().hut_aside / rules().metres;
        found.push_back({things().huts.at(*closes),
                         {middle.x + out.x * far + out.y * aside, middle.y + out.y * far - out.x * aside},
                         std::fmod(rules().hut_way + 60 * std::round((viewer - 90) / 60) + 720, 360),
                         true});
    }
    return found;
}

LevelCrossing level_crossing(Point at, double way, double spread, Surface surface, int age, double viewer) {
    static const std::string CROSS = "cross";
    LevelCrossing found;
    if (rules().pavings.empty() || age < rules().pavings.begin()->first) return found;
    const auto paving = rules().pavings.find(age);
    const int made = surface == DIRT || paving == rules().pavings.end() ? SLEEPERS : paving->second;
    found.planks = Planks{at, way, spread, rules().half(surface) / rules().metres, made};
    const std::string* closes = nullptr;
    if (surface == DIRT) {
        if (age >= rules().crossed_from) closes = &CROSS;
    } else if (const auto look = rules().looks.find(age); look != rules().looks.end()) {
        closes = &look->second;
    }
    if (closes == nullptr) return found;
    const bool minded = table_hash(std::llround(at.x * 28), std::llround(at.y * 28), 671) < 0.5;
    for (const double turn : {90.0, -90.0}) {
        const double away = std::fmod(way + turn + 360, 360);
        const Point out = unit(away);
        double far = spread + rules().closed_at / rules().metres;
        found.closures.push_back({things().crossings.at(*closes), {at.x + out.x * far, at.y + out.y * far}, away, false});
        const double nearer = std::cos((away - viewer) * std::numbers::pi / 180);
        if (surface == DIRT || nearer < 1e-6 || !minded) continue;
        far += rules().hut_along / rules().metres;
        const double aside = rules().hut_aside / rules().metres;
        found.closures.push_back({things().huts.at(*closes),
                                  {at.x + out.x * far + out.y * aside, at.y + out.y * far - out.x * aside},
                                  std::fmod(45.0 + 90 * std::round((viewer - 90) / 90) + 720, 360),
                                  true});
    }
    return found;
}

}  // namespace rail::streets
