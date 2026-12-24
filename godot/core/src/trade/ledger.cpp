#include "ledger.hpp"

#include <algorithm>

#include "../tables.hpp"
#include "store.hpp"

namespace rail {

namespace {

constexpr int YEAR = 12;

Value value_of(const Takings& taken) { return List{taken.output, taken.sold, taken.freight}; }
Takings takings_from(const Value& read) { return {read[0].real(), read[1].real(), read[2].real()}; }

}  // namespace

void Takings::add(const Takings& more, double times) {
    output += more.output * times;
    sold += more.sold * times;
    freight += more.freight * times;
}

bool Ledger::Books::empty() const {
    return !year.any() && !last.any() &&
           std::ranges::all_of(recent, [](const Month& one) { return !one.taken.any() && !one.satisfaction; });
}

void Ledger::load(const Value& read) {
    for (const Value& one : read["books"].list()) {
        auto& [place, books] = books_.emplace_back();
        place = {named<BuildingKind>(one[0].text()), one[1].cell()};
        books.year = takings_from(one[2]);
        books.last = takings_from(one[3]);
        for (const Value& month : one[4].list()) {
            Month& found = books.recent.emplace_back();
            found.taken = takings_from(month[0]);
            if (month[1]) found.satisfaction = month[1].real();
        }
    }
    std::ranges::sort(books_, {}, &std::pair<Place, Books>::first);
    if (read["year"]) year_ = static_cast<int>(read["year"].integer());
    months_ = static_cast<int>(read["months"].integer());
    last_months_ = static_cast<int>(read["last_months"].integer());
    recent_months_ = static_cast<int>(read["recent_months"].integer());
}

Value Ledger::value() const {
    const auto month = [](const Month& one) {
        return List{value_of(one.taken), one.satisfaction ? Value(*one.satisfaction) : Value()};
    };
    return Dict{{"books", listed(books_,
                                 [&](const auto& one) {
                                     const auto& [place, books] = one;
                                     return List{name_of(place.first), place.second, value_of(books.year),
                                                 value_of(books.last), listed(books.recent, month)};
                                 })},
                {"year", year_ ? Value(*year_) : Value()},
                {"months", months_},
                {"last_months", last_months_},
                {"recent_months", recent_months_}};
}

void Ledger::record(const std::vector<std::pair<Place, Month>>& trade, int month) {
    const int year = month / YEAR;
    if (year_ && year != *year_) {
        last_months_ = year == *year_ + 1 ? months_ : 0;
        months_ = 0;
        for (auto& [place, books] : books_) {
            books.last = books.year;
            books.year = {};
        }
        std::erase_if(books_, [](const auto& one) { return one.second.empty(); });
    }
    year_ = year;
    ++months_;
    recent_months_ = std::min(quarter(), recent_months_ + 1);
    for (auto& [place, books] : books_) {
        if (static_cast<int>(books.recent.size()) >= quarter()) books.recent.erase(books.recent.begin());
        books.recent.emplace_back();
    }
    const std::size_t known = books_.size();
    std::size_t next = 0;
    for (const auto& [place, one] : trade) {
        if (!one.taken.any() && !one.satisfaction) continue;
        while (next < known && books_[next].first < place) ++next;
        if (next == known || books_[next].first != place) {
            books_.emplace_back(place, Books{one.taken, {}, {one}});
            continue;
        }
        Books& books = books_[next].second;
        books.year.add(one.taken);
        books.recent.back() = one;
    }
    if (books_.size() > known) std::ranges::sort(books_, {}, &std::pair<Place, Books>::first);
}

const Ledger::Books* Ledger::find(Place place) const {
    const auto found = std::ranges::lower_bound(books_, place, {}, &std::pair<Place, Books>::first);
    return found == books_.end() || found->first != place ? nullptr : &found->second;
}

std::optional<Takings> Ledger::last_year(Place place) const {
    const Books* books = find(place);
    if (last_months_ < YEAR || books == nullptr) return std::nullopt;
    return books->last;
}

Takings Ledger::this_year(Place place) const {
    const Books* books = find(place);
    return books == nullptr ? Takings() : books->year;
}

std::optional<Takings> Ledger::forecast(Place place) const {
    if (recent_months_ == 0) return std::nullopt;
    Takings quarter_taken, year_taken;
    if (const Books* books = find(place))
        for (const Month& month : books->recent) quarter_taken.add(month.taken);
    year_taken.add(quarter_taken, static_cast<double>(YEAR) / recent_months_);
    return year_taken;
}

double Ledger::satisfaction(Place place) const {
    const Books* books = find(place);
    double total = 0.0;
    int months = 0;
    if (books != nullptr)
        for (const Month& month : books->recent)
            if (month.satisfaction) {
                total += *month.satisfaction;
                ++months;
            }
    return months == 0 ? 1.0 : total / months;
}

}  // namespace rail
