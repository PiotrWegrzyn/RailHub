// How high the ground of a land stands and what shows on it: hills one by one over level valleys, and mountains with
// winding ridges, bare rock and snow, by the rules of the Python game's picture (src/railroads/ui/pixel/relief.py).
// Everything here may be asked on any thread, also while what is built changes. Metres are those of the model, x east and
// y south from the same place as the middles of the cells handed over; heights are over the plain.
#pragma once

#include <atomic>
#include <cstdint>
#include <memory>
#include <vector>

#include "grid.hpp"

namespace rail {

class Uplands {
public:
    // What `drawn` tells of a land (land_drawn.hpp), with "metres" to a cell unit, "towards", the way on the plain from
    // what is looked at to who looks, "light", the way to the light the ground is drawn in, "gone", cells where
    // nothing shows, and "afar", cells of which less is to be seen, cut less finely.
    explicit Uplands(const Value& land);

    // Has the ground of a cell lie level, the whole of it or under strips alone, five numbers each: where one begins, x and y,
    // where it ends, and how far it reaches to either side. Neither has it lie as it is by nature. Not for two threads at once.
    void settle(int cell, bool whole, const Floats& strips);
    // Where streets run along a cell: a bit for each of its sides, in the order of the edge normals, then one for each
    // corner a street leaves away from it.
    void run_streets(int cell, int along);

    float height(float x, float y) const;
    Floats heights(const Floats& points) const;  // x and y of each
    // Of each point its height, how hilly it is, how much more light its slope catches than the plain, less than nothing
    // for less, and how far up the mountains it lies: 1 at the line above which no trees stand.
    Floats lies(const Floats& points) const;
    // How finely the ground of each cell is cut: 0 where nothing of it can rise.
    Ints cut() const { return cuts_; }

    // Another plant grows in a cell now, by its number.
    void plant(int cell, int vegetation) { plants_[static_cast<std::size_t>(cell)].store(static_cast<std::uint8_t>(vegetation), std::memory_order_relaxed); }
    // What land lies where by nature, whatever is cleared of it, each running softly into the next: "lands", so many "rows"
    // of so many "cols", and of every one how hot it is, how cold, how barren and how much of a forest, a byte each in one
    // number; "from" and "size" say which part of the plain that is.
    Dict climate() const;

    // The ground of some cells as one mesh. "cells", and for each of them "own", four numbers of the lands there, "met",
    // the same at each corner, "shade", two numbers, and "before", one for each corner and the middle. Gives "verts",
    // "normals", "colours", the lands with "before" in place of the second, half for none, "uvs", which are "shade",
    // "rock", four bytes a corner of the mesh as one number, and "index" with the coarser "index_1" to "index_3".
    Dict lay(const Value& asked) const;

private:
    struct Raster {
        int rows = 0, cols = 0;
        std::vector<float> at;
        float read(float x, float y) const;  // in steps, blended from the four round it
    };
    struct Hill {
        float x, y, across, both, up, high;
    };
    struct Here {
        float up = 0.0F, mountains = 0.0F, hills = 0.0F, cut = 0.0F, within = 0.0F;  // cut: so much lower than by nature
    };
    struct Strip {
        float x, y, to_x, to_y, half;
    };
    using Strips = std::vector<Strip>;
    struct Slope {
        float light, steep;
    };

    static Raster smooth(Raster from, int reach);
    Here here(float x, float y) const;
    float downs(float x, float y) const;
    const Hill& hill(int column, int row) const;
    // The most ground `whole` metres high by nature may rise there for what lies level near it, or less than nothing where
    // none does.
    float most(float x, float y, float mountains, float whole) const;
    float away(int cell, float x, float y) const;
    float by_streets(int cell, float x, float y) const;
    // How finely a cell is cut now: more finely where strips of level ground run by.
    int cuts_now(int cell) const;
    const Strips* strips(int cell) const { return strips_[static_cast<std::size_t>(cell)].load(std::memory_order_acquire); }
    Slope slope(float x, float y) const;
    float climbed(const Here& at, float x, float y) const;
    std::uint32_t rock(const Here& here, float x, float y, Slope slope) const;
    float light_of(float east, float south) const;
    bool lies_level(int cell) const { return level_[static_cast<std::size_t>(cell)].load(std::memory_order_relaxed) != 0; }
    void count(std::unique_ptr<std::atomic<std::uint16_t>[]>& into, int cell, int reach, int by);

    std::shared_ptr<const Grid> grid_;
    float metres_;
    float reach_ = 0.0F;  // from the middle of a cell as far as anything of it lies, its station too
    Point shift_;  // from the middles handed over to where the grid itself has them, in cell units
    Point towards_;
    std::array<float, 3> light_;
    std::vector<Point> corners_;  // from the middle of a cell, in metres
    std::vector<Point> normals_;  // the ways to the middles of its sides
    std::vector<int> mates_;      // the cell across each side from a corner to the next, or -1
    std::vector<bool> mountain_, wet_;
    std::vector<std::uint8_t> warmth_;  // 0 cold, 1 mild, 2 hot
    std::unique_ptr<std::atomic<std::uint8_t>[]> plants_;
    Raster over_valley_, mountains_, peaks_, hills_;
    Ints cuts_;
    std::vector<Hill> tops_;
    int tops_left_ = 0, tops_top_ = 0, tops_across_ = 0, tops_down_ = 0;
    std::unique_ptr<std::atomic<std::uint8_t>[]> level_;
    std::unique_ptr<std::atomic<std::int32_t>[]> streets_;
    std::unique_ptr<std::atomic<const Strips*>[]> strips_;
    std::vector<std::unique_ptr<const Strips>> laid_;  // every one there ever was, as a thread may still read an old one
    std::unique_ptr<std::atomic<std::uint16_t>[]> level_near_, valleys_near_, strips_near_;  // how many lie near each cell
};

}  // namespace rail
