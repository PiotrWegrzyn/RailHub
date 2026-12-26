#include "blocks.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <set>

#include "../distance.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

Block::Kind kind_of(TrackWidth width) {
    switch (width) {
        case TrackWidth::SINGLE: return Block::Kind::SINGLE;
        case TrackWidth::DOUBLE: return Block::Kind::DOUBLE;
        default: return Block::Kind::QUADRUPLE;
    }
}

bool stands_in(Block::Kind kind) {
    return kind == Block::Kind::DOUBLE || kind == Block::Kind::QUADRUPLE || kind == Block::Kind::LANES;
}

Point from(Mark a, Mark b) {
    const Point p = a.point(), q = b.point();
    return {q.x - p.x, q.y - p.y};
}

// Points of track nearer each other than this are one, in cells.
constexpr double CLOSE = 1e-3;

// How far to the left of a way a point lies.
double left_of(Point way, Point to) { return way.x * to.y - way.y * to.x; }

}  // namespace

const Gaps& gaps() {
    const auto real = [](const char* name) { return table("signals", name).real(); };
    static const Gaps GAPS = {real("SIGNAL_GAP"), real("FOLLOW_GAP"), real("SIGHT"), real("SAME"), real("RING_WAIT")};
    return GAPS;
}

bool Blocks::among(const std::vector<Link>& links, const Link& link) {
    return std::find(links.begin(), links.end(), link) != links.end();
}

Blocks::Site& Blocks::made(int cell) {
    int& place = places_[static_cast<std::size_t>(cell)];
    if (place < 0) {
        place = static_cast<int>(sites_.size());
        sites_.emplace_back();
        sites_.back().middle = mark_of(grid_.centre(grid_.cell(cell)));
    }
    return sites_[static_cast<std::size_t>(place)];
}

Blocks::Blocks(const Grid& grid, const Constructions& built, bool guided)
    : grid_(grid), version_(built.railway_version()), guided_(guided), places_(static_cast<std::size_t>(grid.count()), -1) {
    std::set<Cell> stations;
    for (const Cell cell : built.every_station_cell()) stations.insert(cell);
    // On small squares all of a station's platform is the station: signals stand at its ends.
    if (grid.fine() > 1)
        for (const Cell stop : built.stations())
            for (const Cell under : built.platform_squares(stop, built.station_ends(stop))) stations.insert(under);
    std::map<Cell, std::vector<Track>> level;
    for (const Track& piece : built.track()) {
        if (stations.count(piece.cell) || !(guided ? piece.maglev : piece.rails)) continue;
        level[piece.cell].push_back(guided ? guideway_of(piece) : piece);
    }
    // A flyover belongs to the line it carries, not to the track under it: the cells are cut into
    // blocks by the track on the ground, and each flyover then joins the block of its line on both
    // sides, so no signal stands at it.
    std::map<Cell, Track> flyovers;
    std::map<Cell, std::vector<Track>> pieces;
    for (const auto& [cell, here] : level) {
        const Track* over = nullptr;
        if (here.size() > 1)
            for (const Track& piece : here)
                if (built.is_flyover(piece)) over = &piece;
        if (over != nullptr) flyovers.emplace(cell, *over);
        for (const Track& piece : here)
            if (&piece != over) pieces[cell].push_back(piece);
    }
    const auto point = [&](Cell cell, int end) {
        const Point centre = grid.centre(cell), step = grid.track_steps()[static_cast<std::size_t>(end)];
        return mark_of({centre.x + step.x / 2, centre.y + step.y / 2});
    };
    const auto link = [&](const Track& piece) { return Link(point(piece.cell, piece.ends[0]), point(piece.cell, piece.ends[1])); };
    const auto joined_by = [&](Cell cell, int entry) {
        const auto there = pieces.find(cell);
        return there != pieces.end() &&
               std::any_of(there->second.begin(), there->second.end(), [&](const Track& one) { return one.ends_at(entry); });
    };
    const auto kind = [&](Cell cell) {
        const std::vector<Track>& here = pieces.at(cell);
        return here.size() > 1 ? Block::Kind::JUNCTION : kind_of(here.front().width);
    };

    for (const auto& [cell, here] : pieces) made(grid.flat(cell));
    for (const auto& [cell, over] : flyovers)
        for (const Track& piece : level.at(cell)) made(grid.flat(cell)).levels.emplace_back(link(piece), piece == over);

    std::set<Cell> flanking;
    for (const auto& [cell, here] : pieces)
        for (const Track& piece : here)
            for (const int end : piece.ends)
                for (const Cell flank : grid.track_flanks(cell, end)) flanking.insert(flank);
    for (const auto& [cell, here] : pieces) {
        made(grid.flat(cell)).stands = stands_in(kind(cell)) && !flanking.count(cell);
        for (const Track& piece : here) {
            if (piece.width < TrackWidth::DOUBLE) continue;
            made(grid.flat(cell)).doubled.push_back(link(piece));
            for (const int end : piece.ends) {
                const Link ends(mark_of(grid.centre(cell)), mark_of(grid.centre(grid.track_exit(cell, end).cell)));
                for (const Cell flank : grid.track_flanks(cell, end))
                    if (grid.contains(flank)) made(grid.flat(flank)).doubled.push_back(ends);
            }
        }
    }

    const auto runs_on_four = [&](Cell cell, int end) {
        const Exit beyond = grid.track_exit(cell, end);
        if (stations.count(beyond.cell)) return true;
        const auto there = pieces.find(beyond.cell);
        return there != pieces.end() && std::any_of(there->second.begin(), there->second.end(), [&](const Track& one) {
                   return one.width == TrackWidth::QUADRUPLE && one.ends_at(beyond.point);
               });
    };
    for (const auto& [cell, here] : pieces) {
        Site& site = made(grid.flat(cell));
        const Block::Kind own = kind(cell);
        site.four = own == Block::Kind::QUADRUPLE && runs_on_four(cell, here.front().ends[0]) &&
                    runs_on_four(cell, here.front().ends[1]);
        if (own == Block::Kind::JUNCTION)
            for (const Track& piece : here)
                if (piece.width == TrackWidth::QUADRUPLE) site.laned_ways.push_back(link(piece));
        site.laned = site.four || !site.laned_ways.empty();
        any_laned_ = any_laned_ || site.laned;
    }
    for (const auto& [cell, here] : pieces) {
        if (!made(grid.flat(cell)).laned) continue;
        for (const Track& piece : here) {
            if (piece.width != TrackWidth::QUADRUPLE) continue;
            for (const int end : piece.ends) {
                if (!runs_on_four(cell, end)) continue;
                const Link ends(mark_of(grid.centre(cell)), mark_of(grid.centre(grid.track_exit(cell, end).cell)));
                for (const Cell flank : grid.track_flanks(cell, end))
                    if (grid.contains(flank)) made(grid.flat(flank)).laned_corners.push_back(ends);
            }
        }
    }

    // The two-track stretches of quadruple track are blocks of their own, apart from its ends where
    // its tracks come together.
    const auto cut_as = [&](Cell cell) { return site(grid.flat(cell))->four ? Block::Kind::LANES : kind(cell); };
    const auto block_of = [&](Cell cell) {
        const Site* found = pieces.count(cell) ? site(grid.flat(cell)) : nullptr;
        return found == nullptr ? Block{} : found->block;
    };
    std::vector<std::vector<Cell>> groups(pieces.size());
    std::vector<Block::Kind> kinds(pieces.size(), Block::Kind::NONE);
    int number = 0;
    for (const auto& [first, unused] : pieces) {
        const int own = number++;
        if (block_of(first).kind != Block::Kind::NONE) continue;
        const Block::Kind cut = cut_as(first);
        kinds[static_cast<std::size_t>(own)] = cut;
        std::vector<Cell>& group = groups[static_cast<std::size_t>(own)];
        group.push_back(first);
        made(grid.flat(first)).block = {cut, own};
        for (std::size_t next = 0; next < group.size(); ++next) {
            const Cell cell = group[next];
            for (const Track& piece : pieces.at(cell))
                for (const int end : piece.ends) {
                    const Exit beyond = grid.track_exit(cell, end);
                    if (!joined_by(beyond.cell, beyond.point) || cut_as(beyond.cell) != cut) continue;
                    Site& there = made(grid.flat(beyond.cell));
                    if (there.block.kind != Block::Kind::NONE) continue;
                    there.block = {cut, own};
                    group.push_back(beyond.cell);
                }
        }
    }
    std::vector<int> parent(pieces.size());
    for (std::size_t k = 0; k < parent.size(); ++k) parent[k] = static_cast<int>(k);
    const auto root = [&](int one) {
        while (parent[static_cast<std::size_t>(one)] != one) one = parent[static_cast<std::size_t>(one)];
        return one;
    };
    // Plain single line this short between junctions on both ends belongs with them, as no train
    // stands in so little.
    static const auto short_line = static_cast<std::size_t>(table("signals", "SHORT_LINE").integer());
    for (std::size_t own = 0; own < groups.size(); ++own) {
        if (kinds[own] != Block::Kind::SINGLE || groups[own].size() >= short_line) continue;
        std::vector<Block> beside;
        for (const Cell cell : groups[own])
            for (const Track& piece : pieces.at(cell))
                for (const int end : piece.ends) {
                    const Block there = block_of(grid.track_exit(cell, end).cell);
                    if (there != Block{Block::Kind::SINGLE, static_cast<int>(own)}) beside.push_back(there);
                }
        if (beside.empty() || std::any_of(beside.begin(), beside.end(), [](const Block& one) { return one.kind != Block::Kind::JUNCTION; }))
            continue;
        for (const Block& other : beside)
            parent[static_cast<std::size_t>(root(other.number))] = root(static_cast<int>(own));
    }
    std::set<int> merged;
    for (std::size_t k = 0; k < parent.size(); ++k)
        if (root(static_cast<int>(k)) != static_cast<int>(k)) merged.insert(root(static_cast<int>(k)));
    for (const auto& [cell, here] : pieces) {
        Block& block = made(grid.flat(cell)).block;
        const int found = root(block.number);
        if (merged.count(found)) block = {Block::Kind::JUNCTION, found};
    }
    // Track of a junction through a corner runs between the two cells beside it, so a train standing
    // on plain line in either would be in its way: those cells belong with it.
    for (const auto& [cell, here] : pieces) {
        const Block own = block_of(cell);
        if (own.kind != Block::Kind::JUNCTION) continue;
        for (const Track& piece : here)
            for (const int end : piece.ends)
                for (const Cell flank : grid.track_flanks(cell, end))
                    if (pieces.count(flank) && block_of(flank).kind != Block::Kind::JUNCTION)
                        made(grid.flat(flank)).block = own;
    }
    // Each flyover's block: that of its line where the line runs on as the same plain track on both
    // sides.
    number = static_cast<int>(pieces.size());
    std::vector<int> laid_over;
    for (const auto& [cell, flyover] : flyovers) {
        std::array<Block, 2> sides;
        for (std::size_t k = 0; k < 2; ++k) {
            const Exit beyond = grid.track_exit(cell, flyover.ends[k]);
            if (joined_by(beyond.cell, beyond.point)) sides[k] = block_of(beyond.cell);
        }
        const auto [first, second] = sides;
        const bool plain = first.kind != Block::Kind::NONE && first.kind != Block::Kind::JUNCTION;
        Block block = {kind_of(flyover.width), number++};
        if (plain && (second == first || second == Block{})) {
            block = first;
        } else if (second != Block{} && second.kind != Block::Kind::JUNCTION && first == Block{}) {
            block = second;
        } else if (plain && second.kind == first.kind) {
            block = first;
            for (Site& other : sites_)
                if (other.block == second) other.block = first;
            for (const int other : laid_over)
                if (made(other).over_block == second) made(other).over_block = first;
        }
        Site& own = made(grid.flat(cell));
        own.has_over = true;
        own.over = link(flyover);
        own.over_block = block;
        own.over_stands = stands_in(block.kind);
        if (flyover.width >= TrackWidth::DOUBLE) own.doubled.push_back(own.over);
        laid_over.push_back(grid.flat(cell));
    }

    const auto spot = [&](Cell cell, int end) {
        const Mark at = point(cell, end);
        const Point centre = grid.centre(cell), there = at.point();
        spots_.push_back({at, {centre.x - there.x, centre.y - there.y}, cell});
    };
    for (const auto& [cell, here] : pieces)
        for (const Track& piece : here)
            for (const int end : piece.ends) {
                const Exit beyond = grid.track_exit(cell, end);
                const Site* there = grid.contains(beyond.cell) ? site(grid.flat(beyond.cell)) : nullptr;
                if (there != nullptr && there->has_over && there->over.has(point(beyond.cell, beyond.point))) {
                    if (there->over_block != block_of(cell)) spot(cell, end);
                    continue;
                }
                if (stations.count(beyond.cell) || (pieces.count(beyond.cell) && block_of(beyond.cell) != block_of(cell)))
                    spot(cell, end);
            }
    for (const auto& [cell, flyover] : flyovers)
        for (const int end : flyover.ends) {
            const Cell beyond = grid.track_exit(cell, end).cell;
            if (stations.count(beyond) || block_of(beyond) != made(grid.flat(cell)).over_block) spot(cell, end);
        }
}

Mark Blocks::middle(int cell) const {
    const Site* here = site(cell);
    return here == nullptr ? mark_of(grid_.centre(grid_.cell(cell))) : here->middle;
}

Block Blocks::block_at(int cell, const Across& way) const {
    const Site* here = site(cell);
    if (here == nullptr) return {};
    return here->has_over && here->over == Link(way) ? here->over_block : here->block;
}

bool Blocks::stands_on(int cell, const Across& way) const {
    const Site* here = site(cell);
    if (here == nullptr) return false;
    return here->has_over && here->over == Link(way) ? here->over_stands : here->stands;
}

bool Blocks::apart(int cell, const Across& one, const Across& other, int lane, int other_lane) const {
    const Site* found = site(cell);
    if (found == nullptr) return false;
    const Site& here = *found;
    if (!here.levels.empty()) {
        const auto level = [&](const Across& way) {
            const Link link(way);
            for (const auto& [each, over] : here.levels)
                if (each == link) return over ? 1 : 0;
            return -1;
        };
        const int mine = level(one), theirs = level(other);
        if (mine >= 0 && theirs >= 0 && mine != theirs) return true;
        if (mine == 1 && theirs == 1) return one.reverse_of(other) && among(here.doubled, Link(one));
    }
    if (one == other)
        return lane != other_lane &&
               (here.four || among(here.laned_ways, Link(one)) || among(here.laned_corners, Link(one)));
    if (one.reverse_of(other)) return among(here.doubled, Link(one));
    if (turns_apart(here, one, other)) return true;
    if (lane == other_lane || !among(here.laned_ways, Link(one)) || !among(here.laned_ways, Link(other))) return false;
    return branches_apart(here, one, other, lane, other_lane);
}

bool Blocks::takes_lane(int cell, const Across& way) const {
    const Site* here = site(cell);
    if (here == nullptr) return false;
    const Link link(way);
    if (among(here->laned_corners, link)) return true;
    if (!here->laned || (here->has_over && here->over == link)) return false;
    return here->four || among(here->laned_ways, link);
}

std::optional<int> Blocks::natural_lane(int cell, const Across& way) const {
    const Site* here = site(cell);
    if (here == nullptr) return std::nullopt;
    std::vector<Across> others;
    for (const Link& other : here->laned_ways) {
        if (other == Link(way)) continue;
        if (other.has(way.exit) && !other.has(way.entry))
            others.push_back({other.beside(way.exit), way.exit});
        else if (other.has(way.entry) && !other.has(way.exit))
            others.push_back({way.entry, other.beside(way.entry)});
    }
    if (others.empty()) return std::nullopt;
    for (const int lane : {SLOW_LANE, FAST_LANE})
        if (std::all_of(others.begin(), others.end(),
                        [&](const Across& other) { return branches_apart(*here, way, other, lane, 1 - lane); }))
            return lane;
    return std::nullopt;
}

// Two ways across a junction going opposite ways on the double track they share beyond one end keep
// apart unless the one going out crosses the track of the one coming in: trains keep to the track to
// the left of the way they go.
bool Blocks::turns_apart(const Site& here, const Across& one, const Across& other) {
    Mark shared, coming, going;
    if (one.exit == other.entry && one.entry != other.exit) {
        shared = one.exit, coming = one.entry, going = other.exit;
    } else if (one.entry == other.exit && one.exit != other.entry) {
        shared = one.entry, coming = other.entry, going = one.exit;
    } else {
        return false;
    }
    if (!among(here.doubled, Link(one)) || !among(here.doubled, Link(other))) return false;
    const Point way = from(here.middle, shared);
    return left_of(way, from(here.middle, going)) < left_of(way, from(here.middle, coming)) - gaps().same;
}

// Two ways going the same way across a junction of quadruple track that meet or part there keep
// apart if the one whose other end lies further to the left takes the slow track, the outer one, and
// the other the fast.
bool Blocks::branches_apart(const Site& here, const Across& one, const Across& other, int lane, int other_lane) {
    Point way;
    double mine = 0.0, theirs = 0.0;
    if (one.exit == other.exit && one.entry != other.entry) {
        way = from(here.middle, one.exit);
        mine = left_of(way, from(here.middle, one.entry));
        theirs = left_of(way, from(here.middle, other.entry));
    } else if (one.entry == other.entry && one.exit != other.exit) {
        way = from(one.entry, here.middle);
        mine = left_of(way, from(here.middle, one.exit));
        theirs = left_of(way, from(here.middle, other.exit));
    } else {
        return false;
    }
    if (std::fabs(mine - theirs) < gaps().same) return false;
    return mine > theirs ? lane == SLOW_LANE && other_lane == FAST_LANE : other_lane == SLOW_LANE && lane == FAST_LANE;
}

std::vector<const SignalSpot*> Blocks::occupied(const std::vector<std::unique_ptr<Train>>& trains) const {
    struct Held {
        Block block;
        const Train* train;
    };
    std::vector<Held> held;
    for (const auto& train : trains) {
        if (train->engine->maglev() != guided_) continue;
        for (const Claim& claim : train->claims) {
            if (claim.soft) continue;
            const Block block = block_at(claim.pass.cell, across(claim.pass));
            if (block.kind != Block::Kind::NONE && (held.empty() || held.back().train != train.get() || !(held.back().block == block)))
                held.push_back({block, train.get()});
        }
    }
    // Whether a train's way leads past a signal into its block, however the track bends beyond it.
    const auto past = [&](const Train& train, const SignalSpot& spot) {
        if (!train.path || !train.path->crossings) return false;
        const Point at = spot.at.point();
        const int cell = grid_.flat(spot.cell);
        return std::any_of(train.path->crossings->begin(), train.path->crossings->end(), [&](const Pass& one) {
            return one.cell == cell && !one.touch && distance(one.entry.point(), at) < CLOSE;
        });
    };
    std::vector<const SignalSpot*> found;
    for (const SignalSpot& spot : spots_) {
        const Site* here = site(grid_.flat(spot.cell));
        if (here == nullptr || here->block.kind == Block::Kind::NONE) continue;
        const bool one_way = stands_in(here->block.kind);
        if (std::any_of(held.begin(), held.end(), [&](const Held& one) {
                return one.block == here->block && (!one_way || past(*one.train, spot));
            }))
            found.push_back(&spot);
    }
    return found;
}

}  // namespace rail
