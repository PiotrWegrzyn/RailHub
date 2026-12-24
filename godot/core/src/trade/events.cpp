#include "events.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>

#include "../tables.hpp"
#include "../words.hpp"

namespace rail {

namespace {

const Value& rule(const char* constant) { return table("events", constant); }

template <class E>
std::vector<std::pair<E, double>> amounts(const Value& read) {
    std::vector<std::pair<E, double>> found;
    for (const auto& [name, amount] : read.dict()) found.emplace_back(named<E>(name), amount.real());
    return found;
}

std::vector<std::pair<std::pair<BuildingKind, Need>, double>> by_kind(const Value& read) {
    std::vector<std::pair<std::pair<BuildingKind, Need>, double>> found;
    for (const auto& [key, amount] : read.dict()) {
        const auto bar = key.find('|');
        found.push_back({{named<BuildingKind>(key.substr(0, bar)), named<Need>(key.substr(bar + 1))}, amount.real()});
    }
    return found;
}

By<BuildingKind, bool> marked(const Value& list) {
    By<BuildingKind, bool> found(false);
    for (const BuildingKind kind : names_in<BuildingKind>(list)) found[kind] = true;
    return found;
}

template <class E>
double amount_in(const std::vector<std::pair<E, double>>& amounts, const E& one) {
    for (const auto& [name, amount] : amounts)
        if (name == one) return amount;
    return 1.0;
}

std::string signed_percent(double factor) {
    char text[32];
    std::snprintf(text, sizeof text, "%+.0f%%", (factor - 1) * 100);
    return text;
}

bool happens(const Event& event, int year, bool east) { return event.lasts(year) && (east || !event.east_only); }

}  // namespace

const std::vector<Event>& events() {
    static const std::vector<Event> EVENTS = [] {
        std::vector<Event> found;
        for (const Value& read : rule("EVENTS").list()) {
            Event one;
            one.year = static_cast<int>(read["year"].integer());
            one.month = static_cast<int>(read["month"].integer());
            one.years = static_cast<int>(read["years"].integer());
            one.title = read["title"].text();
            one.story = read["story"].text();
            one.wants = amounts<Need>(read["wants"]);
            one.rest = read["rest"].real();
            one.homes_only = read["homes_only"].truth();
            one.kind_wants = by_kind(read["kind_wants"]);
            one.adds = by_kind(read["adds"]);
            one.makes = amounts<Good>(read["makes"]);
            one.prices = amounts<Good>(read["prices"]);
            one.travels = amounts<Good>(read["travels"]);
            one.pilgrims = read["pilgrims"].real();
            one.east_only = read["east_only"].truth();
            one.war = read["war"].truth();
            one.towers_fall = static_cast<int>(read["towers_fall"].integer());
            one.ends_orders = names_in<BuildingKind>(read["ends_orders"]);
            one.big = read["big"].truth();
            found.push_back(std::move(one));
        }
        return found;
    }();
    return EVENTS;
}

bool orders_ended(BuildingKind kind, int year) {
    return std::ranges::any_of(events(), [&](const Event& one) {
        return one.lasts(year) && std::ranges::find(one.ends_orders, kind) != one.ends_orders.end();
    });
}

int pilgrim_months() { return static_cast<int>(rule("PILGRIM_MONTHS").integer()); }

bool in_eastern_bloc(const Value& bounds) {
    const Value& bloc = rule("EASTERN_BLOC");
    const double lon = (bounds["west"].real() + bounds["east"].real()) / 2;
    const double lat = (bounds["south"].real() + bounds["north"].real()) / 2;
    return bloc[0].real() <= lon && lon <= bloc[1].real() && bloc[2].real() <= lat && lat <= bloc[3].real();
}

bool is_home(BuildingKind kind) {
    static const auto HOMES = marked(table("goods", "HOMES"));
    return HOMES[kind];
}

bool uses_up(BuildingKind kind) {
    static const auto USES_UP = [] {
        By<BuildingKind, bool> found(false);
        for (const auto& [name, needs] : table("goods", "NEEDS").dict())
            found[named<BuildingKind>(name)] =
                !table("goods", "RECIPES").dict().has(name) && !table("goods", "MAKES").dict().has(name);
        return found;
    }();
    return USES_UP[kind];
}

double Event::factor(BuildingKind kind, Need need) const {
    static const auto RISERS = marked(rule("RISERS"));
    for (const auto& [what, factor] : kind_wants)
        if (what.first == kind && what.second == need) return factor;
    if (!uses_up(kind) || (homes_only && !is_home(kind))) return 1.0;
    for (const auto& [wanted, factor] : wants)
        if (wanted == need) return factor;
    return RISERS[kind] ? rest : 1.0;
}

std::vector<std::string> Event::changes() const {
    const auto number = [](const char* constant) { return table("happenings", constant).real(); };
    const auto whole = [&](const char* constant) { return std::to_string(static_cast<int>(number(constant))); };
    const std::string who = homes_only ? "Homes want " : "Buildings want ";
    std::vector<std::string> lines;
    for (const auto& [need, factor] : wants)
        if (factor != 1) lines.push_back(who + (factor == 0 ? "no" : signed_percent(factor)) + " " + name_of(need));
    if (rest != 1) lines.push_back(who + signed_percent(rest) + " of everything else");
    for (const auto& [what, factor] : kind_wants)
        lines.push_back("Each " + name_of(what.first) + " wants " + signed_percent(factor) + " " + name_of(what.second));
    for (const auto& [what, amount] : adds)
        lines.push_back("Each " + name_of(what.first) + " takes " + name_of(what.second) + ", and makes more with them");
    for (const auto& [good, factor] : makes) lines.push_back(capital(name_of(good)) + " made " + signed_percent(factor));
    for (const auto& [good, factor] : prices) lines.push_back(capital(name_of(good)) + " earns " + signed_percent(factor));
    for (const auto& [good, factor] : travels) lines.push_back(capital(name_of(good)) + " " + signed_percent(factor));
    if (pilgrims != 1)
        lines.push_back("Passengers getting off in the town of St Peter's earn " + signed_percent(pilgrims) + " for " +
                        std::to_string(pilgrim_months()) + " months");
    if (war) {
        char losses[32];
        std::snprintf(losses, sizeof losses, "%.0f%%", number("WAR_LOSSES") * 100);
        const std::string factories = whole("WAR_GUN_FACTORIES");
        lines.push_back("The military grows " + std::to_string(rule("WAR_GROWTH").integer()) + " times as fast");
        lines.push_back(factories + " gun factories open, " + factories + " more where there is no port");
        lines.push_back("When it ends, " + std::string(losses) + " of the military buildings are pulled down");
    }
    if (towers_fall) lines.push_back(std::to_string(towers_fall) + " skyscrapers are pulled down");
    if (years) lines.push_back(years > 1 ? "For " + std::to_string(years) + " years" : "For a year");
    return lines;
}

double rise_of(const Boards& boards, BuildingKind kind, Need need, int year) {
    static const auto NOT_RISING = marked(rule("NOT_RISING"));
    if (NOT_RISING[kind]) return 1.0;
    return boards.of_year(year).want_factor(need) / boards.entry_want(kind, need);
}

double want_factor(const Boards& boards, BuildingKind kind, Need need, int year, bool east) {
    double factor = rise_of(boards, kind, need, year);
    for (const Event& event : events())
        if (happens(event, year, east)) factor *= event.factor(kind, need);
    return factor;
}

std::vector<std::pair<Need, double>> added_needs(BuildingKind kind, int year) {
    std::vector<std::pair<Need, double>> found;
    for (const Event& event : events()) {
        if (!happens(event, year, false)) continue;
        for (const auto& [what, amount] : event.adds) {
            if (what.first != kind) continue;
            const auto known = std::ranges::find(found, what.second, &std::pair<Need, double>::first);
            if (known == found.end()) found.emplace_back(what.second, amount);
            else known->second = amount;
        }
    }
    return found;
}

double make_factor(const Boards& boards, Good good, int year) {
    double factor = boards.of_year(year).make_factor(good);
    for (const Event& event : events())
        if (happens(event, year, false)) factor *= amount_in(event.makes, good);
    return factor;
}

double history_price(Good good, int year) {
    double factor = 1.0;
    for (const Event& event : events())
        if (happens(event, year, false)) factor *= amount_in(event.prices, good);
    return factor;
}

double travel_factor(const Boards& boards, Good good, int year) {
    double factor = boards.of_year(year).make_factor(good);
    for (const Event& event : events())
        if (happens(event, year, false)) factor *= amount_in(event.travels, good);
    return factor;
}

int military_growth(int year) {
    const bool war = std::ranges::any_of(events(), [&](const Event& event) { return event.war && happens(event, year, false); });
    return war ? static_cast<int>(rule("WAR_GROWTH").integer()) : 1;
}

}  // namespace rail
