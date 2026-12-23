#include "roads.hpp"

#include <algorithm>

#include "../tables.hpp"

namespace rail::streets {

Roads::Roads(const Hexes& hexes)
    : hexes_(hexes), came_(static_cast<std::size_t>(hexes.corners())), seen_(static_cast<std::size_t>(hexes.corners())) {}

void Roads::add(int edge) {
    char& runs = runs_[static_cast<std::size_t>(edge)];
    if (runs == 0) all_.push_back(edge);
    runs = 1;
}

int Roads::piece_of(int corner) {
    const auto nearer = [this](int one) -> int& { return nearer_[static_cast<std::size_t>(one)]; };
    if (nearer(corner) == NONE) nearer(corner) = corner;
    while (nearer(corner) != corner) corner = nearer(corner) = nearer(nearer(corner));
    return corner;
}

void Roads::lay(const std::vector<char>& land, const std::vector<int>& roaded) {
    all_.clear();
    runs_.assign(static_cast<std::size_t>(hexes_.edges()), 0);
    nearer_.assign(static_cast<std::size_t>(hexes_.corners()), NONE);
    std::vector<int> corners;
    for (const int cell : roaded)
        for (int side = 0; side < SIDES; ++side) {
            const int other = hexes_.beside(cell, side), edge = hexes_.edge(cell, side);
            if (other == NONE || !land[static_cast<std::size_t>(other)] || runs(edge)) continue;
            add(edge);
            const int a = hexes_.corner(cell, side), b = hexes_.corner(cell, side + 1);
            for (const int corner : {a, b})
                if (nearer_[static_cast<std::size_t>(corner)] == NONE) corners.push_back(corner);
            nearer_[static_cast<std::size_t>(piece_of(a))] = piece_of(b);
        }

    // The pieces from the smallest on, each a list of its corners, and both from the west and north on.
    std::vector<int> number(static_cast<std::size_t>(hexes_.corners()), NONE);
    std::vector<std::vector<int>> pieces;
    hexes_.sort(corners);
    for (const int corner : corners) {
        int& piece = number[static_cast<std::size_t>(piece_of(corner))];
        if (piece == NONE) {
            piece = static_cast<int>(pieces.size());
            pieces.emplace_back();
        }
        pieces[static_cast<std::size_t>(piece)].push_back(corner);
    }
    std::ranges::stable_sort(pieces, {}, [](const std::vector<int>& piece) { return piece.size(); });
    if (pieces.size() > 1)
        for (const std::vector<int>& piece : pieces) join(piece, land);
}

// From a piece of road to the nearest corner of another, at most JOIN_STEPS edges away along those with land on
// both sides.
void Roads::join(const std::vector<int>& piece, const std::vector<char>& land) {
    static const int most = static_cast<int>(table("streets", "town_roads")["JOIN_STEPS"].integer());
    ++search_;
    std::vector<std::pair<int, int>> next;  // corners and how many steps away they are
    for (const int corner : piece) {
        seen_[static_cast<std::size_t>(corner)] = search_;
        came_[static_cast<std::size_t>(corner)] = {};
        next.emplace_back(corner, 0);
    }
    int reached = NONE;
    for (std::size_t at = 0; at < next.size() && reached == NONE; ++at) {
        const auto [corner, steps] = next[at];
        if (steps >= most) break;
        for (int way = 0; way < 3 && reached == NONE; ++way) {
            const int edge = hexes_.edge_from(corner, way);
            if (edge == NONE || !land[static_cast<std::size_t>(Hexes::first_of(edge))] ||
                !land[static_cast<std::size_t>(hexes_.second_of(edge))])
                continue;
            const int there = hexes_.corner_from(corner, way);
            if (seen_[static_cast<std::size_t>(there)] == search_) continue;
            seen_[static_cast<std::size_t>(there)] = search_;
            came_[static_cast<std::size_t>(there)] = {corner, edge};
            if (nearer_[static_cast<std::size_t>(there)] != NONE && piece_of(there) != piece_of(piece.front())) reached = there;
            next.emplace_back(there, steps + 1);
        }
    }
    while (reached != NONE) {
        const Came from = came_[static_cast<std::size_t>(reached)];
        if (from.corner != NONE) {
            add(from.edge);
            nearer_[static_cast<std::size_t>(piece_of(reached))] = piece_of(from.corner);
        }
        reached = from.corner;
    }
}

}  // namespace rail::streets
