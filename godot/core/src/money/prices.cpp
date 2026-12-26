#include "prices.hpp"

#include <algorithm>
#include <cmath>
#include <map>

#include "../names.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

double number(const char* constant) { return table("finance", constant).real(); }

double by_width(const char* constant, TrackWidth width) {
    return table("finance", constant)[name_of(width)].real();
}

}  // namespace

double era_price(double price, int era) {
    static const double rise = number("ERA_PRICE_RISE");
    static const int since = static_cast<int>(table("finance", "PRICES_ERA").integer());
    return price * std::pow(1.0 + rise, era - since);
}

double station_price(int era) { return era_price(number("STATION_PRICE"), era); }

double level_price(int level, int era) {
    return era_price(level <= 1 ? number("STATION_PRICE") : table("finance", "LEVEL_PRICES")[level - 2].real(), era);
}

double storage_price(int upgrades, int era) {
    return era_price(number("STORAGE_PRICE") * std::pow(number("STORAGE_GROWTH"), upgrades), era);
}

int guideway_beams(const Track& piece) { return piece.guideway ? static_cast<int>(*piece.guideway) : 0; }

double track_price(const Track& piece, const Ground& ground, int fine) {
    const double laid = number("TRACK_PRICE") + (piece.electric ? number("WIRES_PRICE") : 0.0);
    const double factor = track_rules_for(ground, piece.bed, piece.bridge).price_factor;
    const double guideway = number("MAGLEV_TRACK_PRICE") * guideway_beams(piece);
    const double whole = laid * factor * by_width("TRACK_WIDTH_FACTORS", piece.width) + guideway;
    return fine == 1 ? whole : whole / fine;
}

double station_upkeep(int level, int era) { return number("STATION_UPKEEP_SHARE") * level_price(level, era) / 12; }

double track_upkeep(const std::vector<Track>& pieces, int fine) {
    static const double plain = number("TRACK_UPKEEP");
    static const double wires = number("ELECTRIC_TRACK_UPKEEP");
    static const double maglev = number("MAGLEV_TRACK_UPKEEP");
    static const std::map<TrackWidth, double> widths = [] {
        std::map<TrackWidth, double> found;
        for (const auto width : all_of<TrackWidth>()) found[width] = by_width("TRACK_WIDTH_UPKEEP_FACTORS", width);
        return found;
    }();
    std::map<Cell, double> dearest;
    for (const Track& piece : pieces) {
        const double upkeep = plain * widths.at(piece.width) +
                              (piece.electric ? wires * static_cast<int>(piece.width) : 0.0) +
                              maglev * guideway_beams(piece);
        double& most = dearest[piece.cell];
        most = std::max(most, upkeep);
    }
    double sum = 0.0;
    for (const auto& [cell, upkeep] : dearest) sum += upkeep;
    return fine == 1 ? sum : sum / fine;
}

double crew_wage(int era) {
    const auto& wages = table("finance", "CREW_WAGES").list();
    return wages[static_cast<std::size_t>(std::min(std::max(era, 1), static_cast<int>(wages.size())) - 1)].real();
}

double car_trip_price(double places, int generation) {
    static const Ints steps = table("finance", "CAR_GENERATION_STEPS").ints();
    static const double trip = number("CAR_TRIP_PRICE"), place = number("CAR_PLACE_PRICE");
    static const int a_place = static_cast<int>(table("finance", "CAR_PLACES").integer());
    const int step = steps[static_cast<std::size_t>(std::min(std::max(generation, 1), static_cast<int>(steps.size())) - 1)];
    return trip * step + place * (static_cast<int>(places) / a_place);
}

}  // namespace rail
