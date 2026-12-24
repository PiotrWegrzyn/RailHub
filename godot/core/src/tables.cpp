#include "tables.hpp"

namespace rail {

namespace {
Dict& tables() {
    static Dict kept;
    return kept;
}
}  // namespace

void add_table(std::string_view module, std::string_view json) { tables().set(module, read_json(json)); }

bool has_table(std::string_view module) { return tables().has(module); }

const Value& table(std::string_view module, std::string_view constant) {
    const Value* found = tables().find(module);
    if (found == nullptr) throw Wrong("There is no table " + std::string(module) + " in godot/data/tables");
    return found->dict().at(constant);
}

}  // namespace rail
