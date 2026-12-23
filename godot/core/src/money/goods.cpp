#include "goods.hpp"

#include <algorithm>

#include "../tables.hpp"

namespace rail {

namespace {

using Goods = By<Need, std::vector<Good>>;

By<Good, bool> marked(std::string_view constant) {
    By<Good, bool> found(false);
    for (const Good good : names_in<Good>(table("goods", constant))) found[good] = true;
    return found;
}

}  // namespace

double price_of(Good good) {
    static const By<Good, double> PRICES(table("goods", "PRICES"), table("goods", "CARGO_PRICE").real(),
                                         [](const Value& one) { return one.real(); });
    return PRICES[good];
}

double freight_of(Good good) {
    static const double SHARE = table("goods", "FREIGHT_SHARE").real();
    return SHARE * price_of(good);
}

const std::vector<Good>& fits(Need need) {
    static const Goods FITS(table("goods", "FITS"), {}, names_in<Good>);
    return FITS[need];
}

const std::vector<Good>& handed_out(Need need) {
    static const Goods HANDED_OUT(table("goods", "HANDED_OUT"), {}, names_in<Good>);
    return HANDED_OUT[need];
}

bool is_traveller(Good good) {
    static const By<Good, bool> TRAVELLERS = marked("TRAVELLERS");
    return TRAVELLERS[good];
}

bool is_wired(Good good) {
    static const By<Good, bool> WIRED = marked("WIRED");
    return WIRED[good];
}

int need_year(Need need) {
    static const By<Need, int> YEARS(table("goods", "NEED_YEARS"), 0,
                                     [](const Value& one) { return static_cast<int>(one.integer()); });
    return YEARS[need];
}

int need_year(BuildingKind kind, Need need) {
    const Value* own = table("goods", "KIND_NEED_YEARS").find(name_of(kind) + "|" + name_of(need));
    return std::max(need_year(need), own == nullptr ? 0 : static_cast<int>(own->integer()));
}

}  // namespace rail
