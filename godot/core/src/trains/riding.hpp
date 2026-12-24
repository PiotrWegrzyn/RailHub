// Where on the map trains ride (railroads.ui.pixel.lanes): the line each runs along on the track as it
// is drawn, on double track the one on its right and on quadruple track the one it holds; and where on
// it each part of a train stands, held to the rails at two points as a car is by its bogies, and as far
// behind the train's front along the line as it is along the train. Where the tracks of two pieces do
// not meet it runs over from one to the other in an easy S, and where a train turns back in a station
// each part stands on the track in until its middle is there, and from then on on the track out.
#pragma once

#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <unordered_map>
#include <vector>

#include "../building/lines.hpp"
#include "blocks.hpp"
#include "train.hpp"

namespace rail {

class Riding {
public:
    // Metres on the map from its corner, and how high the rails run there over the plain's.
    struct Place {
        double x = 0.0, y = 0.0, up = 0.0;
        bool under = false;  // in a tunnel
    };
    // A place on a train's line, by how far into its way and how far along the line it lies.
    struct Row {
        double into, along;
        Place at;
    };
    struct Stand {
        Place ahead, behind;  // of the part's middle, on the rails
        bool out = false;     // of the stop its train comes out of
        bool under = false;   // from end to end inside a tunnel
    };

    Riding(const Constructions& built, const Land& land, bool guided)
        : built_(built), land_(land), grid_(land.grid()), guided_(guided) {}

    // Where parts of a train stand, by how far behind its front the middle of each is and half its
    // length, in metres.
    void stand(const Train& train, const Blocks& blocks, const std::vector<std::pair<double, double>>& parts,
               std::vector<Stand>& found);
    void forget(const Train& train) { kept_.erase(&train); }
    // How far the outermost track lies to the right of the way over a cell's track point, in metres,
    // and how high; nothing where no track of that cell ends there.
    struct Edge {
        double right, up;
        bool under;
    };
    std::optional<Edge> edge(Cell cell, int point);

private:
    // A stretch of a train's way along a piece of track: over which of the piece's ends it comes in
    // and goes out, -1 for from its middle or to it.
    struct Stretch {
        Cell cell;
        const Lanes* piece = nullptr;
        int in = -1, out = -1;
        bool forward() const { return in == 0 || out == 1; }
    };
    // The part of a line between two places its way starts or turns back at: its rows, and how far
    // along it what stands on it has its middle at least.
    struct Leg {
        std::size_t begin = 0, end = 0;
        double from = -std::numeric_limits<double>::infinity();
    };
    struct Lanings {
        std::map<int, int> cells;
        int rest = 0;
        bool operator==(const Lanings&) const = default;
    };
    // What a train's tracks follow from: the cells it holds, on which track, and which of them it has
    // come to.
    struct Holding {
        int cell, lane;
        double start;
        bool come_to;
        bool operator==(const Holding&) const = default;
    };
    struct Line {
        WayPtr path, came;
        Lanings lanes;
        std::vector<Holding> holds;
        bool settled = false;  // whether the tracks come out the same as long as it holds the same
        int version = -1;
        double from = 0.0, to = 0.0, length = 0.0;
        bool to_start = false;
        std::vector<Row> rows;
        std::vector<Leg> legs;
        WayPtr held_for;
        std::map<int, int> held;
    };

    void keep_current();
    const std::vector<Lanes>& laid(Cell cell);
    bool relane(const Train& train, const Blocks& blocks, Line& line);
    Lanings lanes_of(const Train& train, const Blocks& blocks, Line& kept) const;
    void lay(const Train& train, Line& line);
    Stretch stretch(const Way& way, std::size_t index);
    int point_at(Point off) const;
    void ride(const Way& way, std::size_t index, const Lanings& lanes, double shift, std::vector<Row>& rows);
    std::pair<int, int> tracks(const Way& way, std::size_t index, const Stretch& stretch, const Lanings& lanes);
    int lane_at(const Way& way, std::size_t index, const Lanings& lanes) const;
    std::optional<std::size_t> across(const Way& way, std::size_t index, const Stretch& stretch, int end);
    std::optional<double> met_side(const Way& way, std::size_t index, const Stretch& stretch, int end,
                                   const Lanings& lanes, bool plain, bool wide);
    static int track_of(const Lanes& piece, bool forward, int lane);
    double side(const Lanes& piece, int track, int end, bool forward) const;

    const Constructions& built_;
    const Land& land_;
    const Grid& grid_;
    bool guided_;
    int version_ = -1;
    std::unique_ptr<Lines> lines_;
    std::unordered_map<int, std::vector<Lanes>> laid_;
    std::unordered_map<const Train*, Line> kept_;
    std::vector<Holding> holds_;
};

}  // namespace rail
