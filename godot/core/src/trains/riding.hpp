// Where on the map trains ride (railroads.ui.pixel.lanes): the line each runs along on the track as it
// is drawn, on double track the one on its right and on quadruple track the one it holds; and where on
// it each part of a train stands, held to the rails at two points as a car is by its bogies, and as far
// behind the train's front along the line as it is along the train.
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
    struct Stand {
        Place ahead, behind;  // of the part's middle, on the rails
        bool out = false;     // of the stop its train comes out of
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
    struct Stretch {
        Cell cell;
        const Lanes* piece = nullptr;
        bool inward = false;    // whether it runs in to the middle of its cell
        bool at_first = false;  // whether its edge is the piece's first end
        bool forward() const { return at_first == inward; }
    };
    struct Row {
        double into, along;
        Place at;
    };
    struct Lanings {
        std::map<int, int> cells;
        int rest = 0;
        bool operator==(const Lanings&) const = default;
    };
    struct Line {
        WayPtr path, came;
        Lanings lanes;
        int version = -1;
        double from = 0.0, to = 0.0, length = 0.0;
        bool to_start = false;
        std::vector<Row> rows;
        double out_of = -std::numeric_limits<double>::infinity();
        WayPtr held_for;
        std::map<int, int> held;
    };

    void keep_current();
    const std::vector<Lanes>& laid(Cell cell);
    Lanings lanes_of(const Train& train, const Blocks& blocks, Line& kept) const;
    void lay(const Train& train, Line& line);
    Stretch stretch(const Way& way, std::size_t index);
    int point_at(Point off) const;
    void ride(const Way& way, std::size_t index, const Lanings& lanes, double shift, std::vector<Row>& rows);
    std::pair<int, int> tracks(const Way& way, std::size_t index, const Stretch& stretch, const Lanings& lanes);
    int lane_at(const Way& way, std::size_t index, const Lanings& lanes) const;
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
};

}  // namespace rail
