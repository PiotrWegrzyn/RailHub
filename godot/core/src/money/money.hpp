// The company's cash and its books: what came in and went out each month, by what it was for
// (railroads.sim.finance). Building needs the cash for it; upkeep is charged whatever the cash.
#pragma once

#include <optional>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "../game.hpp"

namespace rail {

// Money in (above 0) and out (below 0) by what it was for, in the order each first came up.
class Books {
public:
    Books() = default;
    explicit Books(const Dict& read);
    Dict dict() const;

    void add(std::string_view what, double amount);
    void add(const Books& other);
    double of(std::string_view what) const;
    const std::vector<std::pair<std::string, double>>& lines() const { return lines_; }

private:
    std::vector<std::pair<std::string, double>> lines_;
};

class Money final : public Module {
public:
    explicit Money(Game& game) : game_(game) {}

    void load(const Dict& start) override;
    void save(Dict& start) const override;
    void enter(Api& api) override;
    void roll(double) override { at_first_ = cash; }

    double cash = 0.0;
    double at_first() const { return at_first_; }  // the cash as this frame began
    bool can_afford(double price) const;
    // Why the player can't pay for something: "{what} costs $X; you have $Y."; nothing if they can.
    Problem short_of(double price, std::string_view what) const;
    bool pay(double price, std::string_view what);  // if there is cash enough
    void spend(double amount, std::string_view what);
    void earn(double amount, std::string_view what);

    const Books& this_month() const { return month_; }
    const Books& last_month() const { return last_month_; }
    // Files the month just ended in its year's books and starts another one, in this year.
    void close_month(int year);

    struct Period {
        int year;
        int index;  // which of its year's periods, from 0
        Books books;
    };
    // Every period of 1, 3 or 12 months so far, the one on the books now last.
    std::vector<Period> periods(int length) const;
    Books year_books(int year) const;  // with this month's, if it is in that year

private:
    int month_number(int year) const;

    Game& game_;
    double at_first_ = 0.0;
    Books month_, last_month_;
    std::vector<Period> months_;  // each month closed, its index the month in its year
    std::vector<std::pair<int, Books>> years_;
    std::optional<int> books_year_;  // of the month on the books now
};

}  // namespace rail
