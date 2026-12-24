#include "points.hpp"

#include "../money/by.hpp"
#include "../tables.hpp"

namespace rail {

namespace {

template <class T, class Work>
By<BuildingKind, T> for_each_kind(Work work) {
    By<BuildingKind, T> found;
    for (const BuildingKind kind : all_of<BuildingKind>()) found[kind] = work(kind);
    return found;
}

double a_point_sends(Points points) {
    static const By<Points, double> PASSENGERS(table("ladders", "PASSENGERS_PER_POINT"), 0.0,
                                               [](const Value& v) { return v.real(); });
    return PASSENGERS[points];
}

}  // namespace

const std::vector<std::pair<Points, int>>& given_by(BuildingKind kind) {
    static const auto GIVEN = for_each_kind<std::vector<std::pair<Points, int>>>([](BuildingKind one) {
        std::vector<std::pair<Points, int>> found;
        if (const Value* own = table("ladders", "POINTS").find(name_of(one)))
            found.emplace_back(named<Points>((*own)[0].text()), static_cast<int>((*own)[1].integer()));
        if (const Value* also = table("ladders", "ALSO_GIVES").find(name_of(one)))
            for (const auto& [points, value] : also->dict()) found.emplace_back(named<Points>(points), static_cast<int>(value.integer()));
        return found;
    });
    return GIVEN[kind];
}

std::pair<Points, int> points_of(BuildingKind kind) {
    static const auto OWN = for_each_kind<std::pair<Points, int>>([](BuildingKind one) {
        const Value* own = table("ladders", "POINTS").find(name_of(one));
        return own == nullptr ? std::pair<Points, int>() : std::pair(named<Points>((*own)[0].text()), static_cast<int>((*own)[1].integer()));
    });
    return OWN[kind];
}

int place_of(BuildingKind kind) {
    static const auto PLACES = [] {
        const Dict& points = table("ladders", "POINTS").dict();
        By<BuildingKind, int> found(static_cast<int>(points.size()));
        int next = 0;
        for (const auto& [name, own] : points) found[named<BuildingKind>(name)] = next++;
        return found;
    }();
    return PLACES[kind];
}

int people_in(BuildingKind kind) {
    static const auto PEOPLE = for_each_kind<int>([](BuildingKind one) {
        int people = 0;
        for (const auto& [points, value] : given_by(one)) people += points == Points::POPULATION ? value : 0;
        return people;
    });
    return PEOPLE[kind];
}

double passengers_of(BuildingKind kind) {
    static const auto SENT = for_each_kind<double>([](BuildingKind one) {
        double sent = 0.0;
        for (const auto& [points, value] : given_by(one)) sent += a_point_sends(points) * value;
        return sent;
    });
    return SENT[kind];
}

double boarders_of(BuildingKind kind) {
    static const auto SENT = for_each_kind<double>([](BuildingKind one) {
        const auto [points, value] = points_of(one);
        return a_point_sends(points) * value;
    });
    return SENT[kind];
}

}  // namespace rail
