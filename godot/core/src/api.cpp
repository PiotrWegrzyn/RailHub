#include "api.hpp"

namespace rail {

const Value* Args::find(std::string_view name) const {
    const Value* found = given_.find(name);
    return found == nullptr || found->is_null() ? nullptr : found;
}

const Value& Args::operator[](std::string_view name) const {
    if (const Value* found = find(name)) return *found;
    throw Wrong("It needs \"" + std::string(name) + "\"");
}

int Args::integer(std::string_view name, int otherwise) const {
    const Value* found = find(name);
    return found == nullptr ? otherwise : static_cast<int>(found->integer());
}

double Args::real(std::string_view name, double otherwise) const {
    const Value* found = find(name);
    return found == nullptr ? otherwise : found->real();
}

bool Args::truth(std::string_view name, bool otherwise) const {
    const Value* found = find(name);
    return found == nullptr ? otherwise : found->truth();
}

std::string Args::text(std::string_view name, std::string_view otherwise) const {
    const Value* found = find(name);
    return found == nullptr ? std::string(otherwise) : found->text();
}

Dict done(std::string message) { return {{"ok", true}, {"message", std::move(message)}}; }
Dict refused(std::string why) { return {{"ok", false}, {"message", std::move(why)}}; }

namespace {
void enter(std::map<std::string, Api::Call, std::less<>>& calls, std::string name, Api::Call call) {
    const auto [place, fresh] = calls.emplace(std::move(name), std::move(call));
    if (!fresh) throw Wrong("Two parts of the rules enter \"" + place->first + "\"");
}
}  // namespace

void Api::question(std::string name, Call call) { enter(questions_, std::move(name), std::move(call)); }
void Api::action(std::string name, Call call) { enter(actions_, std::move(name), std::move(call)); }

bool Api::has(std::string_view name) const {
    return questions_.find(name) != questions_.end() || actions_.find(name) != actions_.end();
}

Value Api::ask(std::string_view name, const Dict& args, std::string& trouble) const {
    const auto found = questions_.find(name);
    if (found == questions_.end()) {
        trouble = "The core has no question \"" + std::string(name) + "\"";
        return {};
    }
    try {
        return found->second(Args(args));
    } catch (const std::exception& wrong) {
        trouble = "ask " + std::string(name) + " " + Value(args).json() + ": " + wrong.what();
        return {};
    }
}

Value Api::act(std::string_view name, const Dict& args, std::string& trouble) const {
    const auto found = actions_.find(name);
    if (found == actions_.end()) {
        trouble = "The core has no action \"" + std::string(name) + "\"";
        return refused("That can't be done yet");
    }
    try {
        const Value answer = found->second(Args(args));
        if (after) after();
        return answer;
    } catch (const std::exception& wrong) {
        trouble = "act " + std::string(name) + " " + Value(args).json() + ": " + wrong.what();
        return refused(wrong.what());
    }
}

List Api::names() const {
    List found;
    for (const auto& [name, call] : questions_) found.push_back(Dict{{"name", name}, {"kind", "ask"}});
    for (const auto& [name, call] : actions_) found.push_back(Dict{{"name", name}, {"kind", "act"}});
    return found;
}

}  // namespace rail
