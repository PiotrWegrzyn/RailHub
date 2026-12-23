#include "building.hpp"

namespace rail {

void Works::load(const Dict& start) {
    const Value* read = start.find("building");
    if (read == nullptr) return;
    stations_.load(*read);
    anger_ = static_cast<int>((*read)["anger"].integer());
    opened_.load((*read)["opened"]);
}

void Works::save(Dict& start) const {
    Dict found = stations_.start().dict();
    found.set("anger", anger_);
    found.set("opened", opened_.start());
    start.set("building", std::move(found));
}

void Works::enter(Api& api) { enter_stations(api); }

void Works::month(const Turn&) {}

}  // namespace rail
