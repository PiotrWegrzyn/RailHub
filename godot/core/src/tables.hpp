// The numbers and lists the rules are made of, one table for each module of the Python game, as
// tools/godot/tables.py writes them: table("finance", "TRACK_PRICE").real(). Read what a rule needs
// often into fields of its own once, the first time it is used.
#pragma once

#include <string_view>

#include "value.hpp"

namespace rail {

void add_table(std::string_view module, std::string_view json);
bool has_table(std::string_view module);
const Value& table(std::string_view module, std::string_view constant);

}  // namespace rail
