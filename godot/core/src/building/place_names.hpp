// Station names from the real places on the map (railroads.places): the town a station stands in,
// else the closest place, numbered from the second of a name on; with no place near, Station 1, 2…
#pragma once

#include <map>
#include <optional>
#include <string>
#include <vector>

#include "../land.hpp"

namespace rail {

struct Place {
    std::string name;
    double lon;
    double lat;
    double people;
};

class PlaceNames {
public:
    explicit PlaceNames(const Land& land) : land_(land) {}
    void load(const Value& start);
    void save(Dict& start) const;

    // Given the first time it is asked for, and kept.
    const std::string& of(Cell station);
    void moved(Cell from, Cell to);

    // The town whose reach the cell lies deepest within, else the closest place not too far off.
    std::optional<std::string> town_at(Cell cell) const;

private:
    bool taken(const std::string& name) const;

    const Land& land_;
    std::vector<Place> places_;
    std::map<Cell, std::string> names_;
    int numbered_ = 0;
};

}  // namespace rail
