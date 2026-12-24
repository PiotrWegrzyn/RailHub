// What windows and the map ask of the rules and do through them, each by a name: a question gives an
// answer and changes nothing, an action changes the game and says how it went. Every part of the
// rules enters its own names (Module::enter); godot/core/API.md lists them all.
#pragma once

#include <functional>
#include <map>
#include <string>
#include <string_view>

#include "value.hpp"

namespace rail {

// The arguments of a call, by name.
class Args {
public:
    explicit Args(const Dict& given) : given_(given) {}

    const Value* find(std::string_view name) const;
    bool has(std::string_view name) const { return find(name) != nullptr; }
    const Value& operator[](std::string_view name) const;  // missing is an error the caller is told of

    Cell cell(std::string_view name) const { return (*this)[name].cell(); }
    int integer(std::string_view name) const { return static_cast<int>((*this)[name].integer()); }
    int integer(std::string_view name, int otherwise) const;
    double real(std::string_view name) const { return (*this)[name].real(); }
    double real(std::string_view name, double otherwise) const;
    bool truth(std::string_view name, bool otherwise = false) const;
    const std::string& text(std::string_view name) const { return (*this)[name].text(); }
    std::string text(std::string_view name, std::string_view otherwise) const;

private:
    const Dict& given_;
};

// What an action answers: whether it was done, and if not, why in words for the player.
Dict done(std::string message = "");
Dict refused(std::string why);

class Api {
public:
    using Call = std::function<Value(const Args&)>;

    void question(std::string name, Call call);
    void action(std::string name, Call call);

    bool has(std::string_view name) const;
    // Null where the name is unknown or the question went wrong, with what went wrong in `trouble`.
    Value ask(std::string_view name, const Dict& args, std::string& trouble) const;
    // Always a dictionary with "ok" and "message"; what went wrong unforeseen is in `trouble` too.
    Value act(std::string_view name, const Dict& args, std::string& trouble) const;
    List names() const;

    std::function<void()> after;  // every action that went through

private:
    std::map<std::string, Call, std::less<>> questions_, actions_;
};

}  // namespace rail
