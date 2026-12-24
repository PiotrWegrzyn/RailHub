#include "money.hpp"

#include <algorithm>
#include <map>

#include "../words.hpp"

namespace rail {

namespace {

constexpr double EPSILON = 1e-9;

}  // namespace

Books::Books(const Dict& read) {
    for (const auto& [what, amount] : read) lines_.emplace_back(what, amount.real());
}

Dict Books::dict() const {
    Dict found;
    for (const auto& [what, amount] : lines_) found.set(what, amount);
    return found;
}

void Books::add(std::string_view what, double amount) {
    for (auto& [name, sum] : lines_) {
        if (name == what) {
            sum += amount;
            return;
        }
    }
    lines_.emplace_back(what, amount);
}

void Books::add(const Books& other) {
    for (const auto& [what, amount] : other.lines_) add(what, amount);
}

double Books::of(std::string_view what) const {
    for (const auto& [name, sum] : lines_)
        if (name == what) return sum;
    return 0.0;
}

void Money::load(const Dict& start) {
    const Value* read = start.find("money");
    if (read == nullptr) return;
    cash = (*read)["cash"].real();
    month_ = Books((*read)["month"].dict());
    last_month_ = Books((*read)["last_month"].dict());
    for (const auto& [year, books] : (*read)["years"].dict()) years_.emplace_back(std::stoi(year), Books(books.dict()));
    for (const Value& one : (*read)["months"].list())
        months_.push_back({static_cast<int>(one[0].integer()), static_cast<int>(one[1].integer()), Books(one[2].dict())});
    if (const Value* year = read->find("books_year")) books_year_ = static_cast<int>(year->integer());
}

void Money::save(Dict& start) const {
    Dict years;
    for (const auto& [year, books] : years_) years.set(std::to_string(year), books.dict());
    List months;
    for (const Period& one : months_) months.push_back(List{one.year, one.index, one.books.dict()});
    start.set("money", Dict{{"cash", cash},
                            {"month", month_.dict()},
                            {"last_month", last_month_.dict()},
                            {"years", years},
                            {"books_year", books_year_ ? Value(*books_year_) : Value()},
                            {"months", months}});
}

void Money::enter(Api& api) {
    api.question("money", [this](const Args&) -> Value {
        return Dict{{"cash", cash}, {"month", month_.dict()}, {"last_month", last_month_.dict()}};
    });
    api.question("note_money", [this](const Args&) { return cash; });
    api.question("books", [this](const Args& args) -> Value {
        List found;
        for (const Period& one : periods(args.integer("months", 12)))
            found.push_back(Dict{{"year", one.year}, {"index", one.index}, {"books", one.books.dict()}});
        return found;
    });
    // What a step of the tutorial gives the player to do it with, or below nothing takes back.
    api.action("tutorial_money", [this](const Args& args) -> Value {
        const double amount = args.real("amount");
        if (amount >= 0) earn(amount, "tutorial");
        else spend(-amount, "tutorial");
        return done();
    });
}

bool Money::can_afford(double price) const { return price <= cash + EPSILON; }

Problem Money::short_of(double price, std::string_view what) const {
    if (can_afford(price)) return std::nullopt;
    return std::string(what) + " costs " + dollars(price) + "; you have " + dollars(cash) + ".";
}

bool Money::pay(double price, std::string_view what) {
    if (!can_afford(price)) return false;
    spend(price, what);
    return true;
}

void Money::spend(double amount, std::string_view what) {
    cash -= amount;
    month_.add(what, -amount);
}

void Money::earn(double amount, std::string_view what) {
    cash += amount;
    month_.add(what, amount);
}

void Money::close_month(int year) {
    const int filed = books_year_.value_or(year);
    auto found = std::ranges::find(years_, filed, &std::pair<int, Books>::first);
    if (found == years_.end()) found = years_.insert(found, {filed, {}});
    found->second.add(month_);
    months_.push_back({filed, month_number(filed), month_});
    books_year_ = year;
    last_month_ = std::move(month_);
    month_ = {};
}

int Money::month_number(int year) const {
    return !months_.empty() && months_.back().year == year ? months_.back().index + 1 : 0;
}

std::vector<Money::Period> Money::periods(int length) const {
    std::map<std::pair<int, int>, Books> found;
    for (const Period& one : months_) found[{one.year, one.index / length}].add(one.books);
    const int now = books_year_.value_or(game_.clock.year());
    found[{now, month_number(now) / length}].add(month_);
    std::vector<Period> listed;
    for (auto& [at, books] : found) listed.push_back({at.first, at.second, std::move(books)});
    return listed;
}

Books Money::year_books(int year) const {
    Books found;
    const auto filed = std::ranges::find(years_, year, &std::pair<int, Books>::first);
    if (filed != years_.end()) found = filed->second;
    if (books_year_ ? year == *books_year_ : filed == years_.end()) found.add(month_);
    return found;
}

}  // namespace rail
