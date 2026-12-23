#include "wires.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <set>

namespace rail {

namespace {

// How far along track without wires that only branches off track with them its sign stands.
constexpr double BRANCH_SIGN = 0.95;

using Edge = std::pair<Cell, int>;

Spot3 along(const Path3& path, double share) {
    std::vector<double> run = {0.0};
    for (std::size_t i = 1; i < path.size(); ++i)
        run.push_back(run.back() + std::hypot(path[i].x - path[i - 1].x, path[i].y - path[i - 1].y));
    const double wanted = share * run.back();
    std::size_t i = 1;
    while (i + 1 < path.size() && run[i] < wanted) ++i;
    const double part = run[i] > run[i - 1] ? std::clamp((wanted - run[i - 1]) / (run[i] - run[i - 1]), 0.0, 1.0) : 0.0;
    const Spot3 a = path[i - 1], b = path[i];
    return {a.x + (b.x - a.x) * part, a.y + (b.y - a.y) * part, a.up + (b.up - a.up) * part};
}

}  // namespace

Wires wires_of(const Constructions& built, const Land& land) {
    const Grid& grid = land.grid();
    Lines ways(built, land);
    Wires found;
    const auto add = [&](const Track& piece) { found.lines.push_back({piece, ways.middle(piece), {}}); };
    for (const Track& piece : built.track())
        if (piece.rails) add(piece);
    std::set<Cell> stops;
    for (const Cell cell : built.every_station_cell()) stops.insert(cell);
    for (const Annex& annex : built.every_annex())
        if (annex.facility == Facility::ENGINE_SHED) stops.insert(annex.cell);
    for (const Cell cell : stops) {
        Track through{.cell = cell, .ends = built.station_ends(cell)};
        for (const int point : through.ends) {
            const Exit exit = grid.track_exit(cell, point);
            for (const Track& other : built.track_at(exit.cell))
                through.electric = through.electric || (other.rails && other.electric && other.ends_at(exit.point));
        }
        add(through);
    }

    // One name for the point track leaves a cell by and the one it comes into the next by.
    const auto edge_of = [&](const Track& piece, int point) {
        const Exit exit = grid.track_exit(piece.cell, point);
        return std::min(Edge{piece.cell, point}, Edge{exit.cell, exit.point});
    };
    std::map<Edge, std::vector<std::size_t>> meeting;
    for (std::size_t i = 0; i < found.lines.size(); ++i)
        for (const int point : found.lines[i].piece.ends) meeting[edge_of(found.lines[i].piece, point)].push_back(i);
    for (Wires::Line& line : found.lines)
        for (std::size_t end = 0; end < 2; ++end) {
            const auto& others = meeting[edge_of(line.piece, line.piece.ends[end])];
            line.stops[end] = std::ranges::count_if(others, [&](std::size_t other) {
                                  return found.lines[other].piece.electric == line.piece.electric;
                              }) == 1;
        }

    // Where wires end altogether a sign stands right at that end; where the track with them runs on and other
    // track only branches off it, a little along each branch, clear of it.
    std::vector<std::pair<std::size_t, std::vector<double>>> gaps;
    for (const auto& [edge, here] : meeting) {
        std::set<Cell> wired;
        std::vector<std::size_t> plain;
        for (const std::size_t i : here)
            if (found.lines[i].piece.electric)
                wired.insert(found.lines[i].piece.cell);
            else
                plain.push_back(i);
        if (wired.empty() || plain.empty()) continue;
        const bool branches = wired.size() == 2;
        if (!branches) plain.resize(1);
        for (const std::size_t i : plain) {
            const Track& piece = found.lines[i].piece;
            double share = edge_of(piece, piece.ends[0]) != edge ? 1.0 : 0.0;
            if (branches) share = std::abs(share - BRANCH_SIGN);
            const auto known = std::ranges::find(gaps, i, [](const auto& one) { return one.first; });
            if (known == gaps.end())
                gaps.push_back({i, {share}});
            else
                known->second.push_back(share);
        }
    }
    for (auto& [i, shares] : gaps) {
        if (shares.size() == 2 && std::max(shares[0], shares[1]) == BRANCH_SIGN &&
            std::min(shares[0], shares[1]) == std::abs(1 - BRANCH_SIGN))
            shares = {0.5};
        for (const double share : shares)
            found.gaps.push_back({found.lines[i].piece, share, along(found.lines[i].middle, share)});
    }
    return found;
}

}  // namespace rail
