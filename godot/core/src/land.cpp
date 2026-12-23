#include "land.hpp"

namespace rail {

namespace {

template <class T>
std::vector<T> layer(const Value& start, const Grid& grid) {
    const Ints read = start.ints();
    if (read.size() != static_cast<std::size_t>(grid.count())) throw Wrong("A layer of the map has the wrong size");
    return std::vector<T>(read.begin(), read.end());
}

template <class T>
Value packed(const std::vector<T>& layer) {
    return Ints(layer.begin(), layer.end());
}

}  // namespace

Land::Land(const Value& start) : name(start["name"].text()), bounds(start["bounds"]), grid_(Grid::made(start["grid"])) {
    const Value& layers = start["layers"];
    terrain = layer<std::uint8_t>(layers["terrain"], *grid_);
    vegetation = layer<std::uint8_t>(layers["vegetation"], *grid_);
    temperature = layer<std::uint8_t>(layers["temperature"], *grid_);
    height_m = layer<std::int16_t>(layers["height_m"], *grid_);
    relief = layer<std::uint8_t>(layers["relief"], *grid_);
    stream = layer<std::uint8_t>(layers["stream"], *grid_);
    if (const Value* held = start.find("locked")) locked = layer<std::uint8_t>(*held, *grid_);
}

Value Land::start() const {
    return Dict{{"name", name},
                {"grid", grid_->start()},
                {"bounds", bounds},
                {"layers", Dict{{"terrain", packed(terrain)},
                                {"vegetation", packed(vegetation)},
                                {"temperature", packed(temperature)},
                                {"height_m", packed(height_m)},
                                {"relief", packed(relief)},
                                {"stream", packed(stream)}}},
                {"locked", locked.empty() ? Value() : packed(locked)}};
}

Ground Land::ground(Cell cell) const {
    const std::size_t i = at(cell);
    return {static_cast<Terrain>(terrain[i]),         static_cast<Vegetation>(vegetation[i]),
            static_cast<Temperature>(temperature[i]), height_m[i],
            static_cast<Relief>(relief[i]),           stream[i] != 0};
}

}  // namespace rail
