// The land of a map: a layer of numbers for each thing known of its cells, row by row.
#pragma once

#include <cstdint>
#include <deque>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "grid.hpp"
#include "names.gen.hpp"

namespace rail {

struct Ground {
    Terrain terrain;
    Vegetation vegetation;
    Temperature temperature;
    int height_m;
    Relief relief;
    bool stream;  // whether a minor river runs through it
};

class Land {
public:
    explicit Land(const Value& start);
    Value start() const;

    const Grid& grid() const { return *grid_; }
    std::shared_ptr<const Grid> shared_grid() const { return grid_; }

    // The land as the railway lies on it: this, or on squares the same land seen on the grid of small squares track
    // is laid on (Grid::finer), where every small square is as the cell it belongs to. Such a view keeps no layers of
    // its own, and its version does not count: `whole` is the land itself.
    const Land& rails() const;
    const Land& whole() const { return over_ == nullptr ? *this : *over_; }

    Ground ground(Cell cell) const;
    Terrain terrain_at(Cell cell) const { return static_cast<Terrain>(whole().terrain[spot(cell)]); }
    // Land the player has not bought, where nothing can be built.
    bool is_locked(Cell cell) const { return !whole().locked.empty() && whole().locked[spot(cell)] != 0; }
    // Where the middle of a cell lies in the world.
    struct Degrees {
        double lon, lat;
    };
    Degrees lonlat(Cell cell) const;

    std::string name;
    Value bounds;  // where the map lies in the world
    std::vector<std::uint8_t> terrain, vegetation, temperature, relief;
    // A bit for each edge a minor river runs across, in the order of Grid::edge_normals.
    std::vector<std::uint8_t> stream;
    std::vector<std::int16_t> height_m;
    std::vector<std::uint8_t> locked;
    // Goes up whenever any of it changes.
    int version = 0;

    // Has something else grow in a cell, as forests come and go.
    void plant(Cell cell, Vegetation grows);
    // The cells where something else grows since a version, or nothing if that is too far back to know.
    std::optional<std::set<Cell>> planted_since(int version) const;

private:
    Land(const Land& over, std::shared_ptr<const Grid> finer);
    std::size_t at(Cell cell) const { return static_cast<std::size_t>(grid_->flat(cell)); }
    // Where the layers of the land itself hold what is known of a cell.
    std::size_t spot(Cell cell) const { return over_ == nullptr ? at(cell) : over_->at(grid_->home(cell)); }

    // The view of the railway's, made when first asked for; a copy of the land makes its own.
    struct Finer {
        Finer() = default;
        Finer(const Finer&) {}
        Finer& operator=(const Finer&) {
            held.reset();
            return *this;
        }
        mutable std::shared_ptr<const Land> held;
    };

    std::shared_ptr<const Grid> grid_;
    const Land* over_ = nullptr;
    Finer finer_;
    std::deque<std::pair<int, Cell>> planted_;  // the version each came with
};

}  // namespace rail
