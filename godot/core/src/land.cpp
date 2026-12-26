#include "land.hpp"

#include <cmath>
#include <numbers>

#include "tables.hpp"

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

Land::Land(const Land& over, std::shared_ptr<const Grid> finer) : name(over.name), grid_(std::move(finer)), over_(&over) {}

const Land& Land::rails() const {
    if (over_ != nullptr) return *this;
    if (finer_.held == nullptr) {
        std::shared_ptr<const Grid> finer = grid_->finer();
        if (finer == nullptr) return *this;
        finer_.held = std::shared_ptr<const Land>(new Land(*this, std::move(finer)));
    }
    return *finer_.held;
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

Land::Degrees Land::lonlat(Cell cell) const {
    static const double km_per_degree = table("geo", "KM_PER_DEGREE_LAT").real();
    const Point at = grid_->centre(cell);
    const Value& bounds = whole().bounds;
    const Value* held = bounds.find("mid_lat");
    const double middle = held ? held->real() : (bounds["south"].real() + bounds["north"].real()) / 2;
    return {bounds["west"].real() +
                at.x * grid_->km_per_cell() / (km_per_degree * std::cos(middle * (std::numbers::pi / 180))),
            bounds["north"].real() - at.y * grid_->km_per_cell() / km_per_degree};
}

void Land::plant(Cell cell, Vegetation grows) {
    static const auto most = static_cast<std::size_t>(table("constructions", "BUILT_LOG").integer());
    vegetation[at(cell)] = static_cast<std::uint8_t>(grows);
    planted_.emplace_back(++version, cell);
    if (planted_.size() > most) planted_.pop_front();
}

std::optional<std::set<Cell>> Land::planted_since(int since) const {
    if (since == version) return std::set<Cell>();
    if (since < 0 || planted_.empty() || planted_.front().first > since + 1 || planted_.back().first != version)
        return std::nullopt;
    std::set<Cell> found;
    for (const auto& [came_with, cell] : planted_)
        if (came_with > since) found.insert(cell);
    return found;
}

Ground Land::ground(Cell cell) const {
    if (over_ != nullptr) return over_->ground(grid_->home(cell));
    const std::size_t i = at(cell);
    return {static_cast<Terrain>(terrain[i]),         static_cast<Vegetation>(vegetation[i]),
            static_cast<Temperature>(temperature[i]), height_m[i],
            static_cast<Relief>(relief[i]),           stream[i] != 0};
}

}  // namespace rail
