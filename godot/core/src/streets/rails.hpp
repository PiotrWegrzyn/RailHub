// Where track runs out of its cells, for the streets it meets there (scenery._beds and _corners_on_track,
// crossings.Exits): what lies on its bed, which corners of a cell its fences end on track at, where it crosses the
// roads, and where the houses of stations stand.
#pragma once

#include <array>
#include <cstdint>
#include <optional>
#include <unordered_map>
#include <vector>

#include "../building/lines.hpp"
#include "../building/stations.hpp"
#include "hexes.hpp"

namespace rail::streets {

// The bed of track where it leaves a cell: the spot it runs out by, the way it runs there and how far from its
// middle the bed reaches at its widest, in cells, and another number for whatever else its track is drawn by there.
struct Bed {
    Point spot, way;
    double reach = 0.0;
    std::uint64_t drawn = 0;
};

// Track with rails leaving a cell on the level ground to run on, which a road there has to cross: by which of its
// track points, and how far from its middle the outermost track lies, in cells.
struct Leaving {
    int cell = NONE;
    int point = 0;
    double spread = 0.0;
};

// The lengths a fence along a side of a cell is built of, from its first end to its second, by the number each counts as
// where it is told which of them stand on track: from both ends inwards.
constexpr std::array<int, 5> LENGTHS = {1, 4, 16, 8, 2};

class Rails {
public:
    Rails(const Constructions& built, const Land& land);

    const std::vector<Leaving>& leaving() const { return leaving_; }
    // The corners of a cell its fences end at on the bed of track, or so near it that they count as on it, a bit each:
    // corner k is the first of side k. Gates keep away from sides between two of them.
    std::uint8_t corners_on_track(int cell) const;
    // Which LENGTHS of a fence along a side of a cell would stand on the bed of track, added up.
    int fence_on_track(int cell, int side) const;
    // Whether a spot by the side of a cell lies on the bed of track leaving the cell there, or less than `clear`
    // cells off it, were the track as wide there as it ever is.
    bool on_bed(int cell, Point at, double clear) const;
    // Whether what reaches straight from one spot there to another, or stands at the one if they are the same, comes onto
    // the bed as the track is drawn: wide track closes up before it meets narrower.
    bool crosses_bed(int cell, Point from, Point to) const;
    // The same number as long as the beds in a cell lie as they do.
    std::uint64_t print(int cell) const;

private:
    void add(const Track& piece, bool station);
    bool ends_at(Cell cell, int point) const;
    void lay_bed(const Track& piece, int point);
    std::uint64_t drawn_by(Cell cell, int point) const;
    // The middle of every track in a cell as it is drawn, in cells on the map.
    const std::vector<std::vector<Point>>& tracks_in(Cell cell) const;

    const Constructions& built_;
    const Grid& grid_;
    std::unordered_map<int, std::vector<Bed>> beds_;
    std::unordered_map<int, std::uint8_t> corners_;
    std::vector<Leaving> leaving_;
    mutable Lines lines_;
    mutable std::unordered_map<int, std::vector<std::vector<Point>>> tracks_;  // of the cells asked for so far
};

// How many tracks run through a station or a platform: as many as the widest coming in has.
TrackWidth width_through(const Constructions& built, const Grid& grid, Cell station);

// The house of a station with its yard, in cells: the spot by its track it stands from, which way back from that,
// how far either way along the track and how far back it reaches.
struct House {
    Point spot, back;
    double along = 0.0, deep = 0.0;

    bool holds(Point at) const;
};
// The level the station in a cell looks, one lower for a platform.
int shown_level(const Constructions& built, const Stations& stations, Cell cell);
// The house of the station in a cell as it stands for a viewer that way from it, in degrees: behind its track.
std::optional<House> house_at(const Constructions& built, const Grid& grid, const Stations& stations, Cell cell,
                              double viewer);

}  // namespace rail::streets
