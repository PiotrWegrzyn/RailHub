// One game: the land, what is built on it, the clock, and the parts of the rules that play on them.
#pragma once

#include <memory>
#include <string_view>
#include <typeinfo>
#include <vector>

#include "api.hpp"
#include "clock.hpp"
#include "constructions.hpp"
#include "land.hpp"
#include "regrid.hpp"

namespace rail {

// A month that begins: how many have since play began, and its year and place in it.
struct Turn {
    int months = 0;
    int year = 0;
    int month = 0;  // 0 is January
    bool new_year() const { return month == 0; }
};

// A part of the rules with what it keeps of a game, such as the trains or the trade. A start and a
// save are the same: each part reads its own keys of it and writes them back.
class Module {
public:
    virtual ~Module() = default;

    // Called once all parts are there, in their order.
    virtual void load(const Dict&) {}
    virtual void save(Dict&) const {}
    virtual void enter(Api&) {}

    // Time passing within a month, as trains roll; none of it while the clock stands, when what the player did
    // is still taken up.
    virtual void roll(double /*months*/) {}
    // Whether a month has to wait before it begins, as a year does until the player picks its cards.
    virtual bool waits(const Turn&) const { return false; }
    // Whether time stands still until the player has read or done something.
    virtual bool holds() const { return false; }
    // A month begins: what a part does before any other plays the month, and then every part its own, both in the
    // order of modules.cpp.
    virtual void begins(const Turn&) {}
    virtual void month(const Turn&) {}

    // The player did something, which may have built or cleared a lot.
    virtual void acted() {}
    // The player built a station, raised one a level, moved one to another cell or pulled one down, which is
    // so already.
    virtual void station_built(Cell) {}
    virtual void station_raised(Cell) {}
    virtual void station_moved(Cell /*from*/, Cell /*to*/) {}
    virtual void station_gone(Cell) {}

    // The game goes on on a bigger map. The cells in what this part saved have moved there already; what else
    // it keeps by its place on the map, such as points and cells by their number, it moves itself.
    virtual void moved(Dict& /*saved*/, const Move&) const {}
};

class Game {
public:
    explicit Game(const Value& start);
    // Goes on from another one, whose map has changed as a whole: whoever remembers a version of it looks at
    // everything anew.
    Game(const Value& start, const Game& before);
    ~Game();
    Game(const Game&) = delete;
    Game& operator=(const Game&) = delete;

    Value save() const;

    // Lets seconds of play pass at the clock's speed: trains move and months that turn are played.
    void advance(double seconds);
    // Plays whole months at once, the trains moving in equal frames through each: for comparing with
    // the Python game, which tools/godot/play.py plays the same way. Nothing the player would be asked
    // holds them up: a year begins with the lowest tiles for the cards not picked.
    void play_months(int months, int frames = 1);
    // Lets this much of a month pass without turning it.
    void roll(double months);
    // Whether time stands still until the player does something a new month waits for.
    bool waiting() const { return !due_.empty(); }
    // How many months have begun since play did.
    int months() const { return clock.months - static_cast<int>(due_.size()); }

    template <class M>
    M& module() const {
        const std::size_t kind = kind_of<M>();
        if (kind >= by_kind_.size() || by_kind_[kind] == nullptr) throw Wrong(std::string("No module ") + typeid(M).name());
        return static_cast<M&>(*by_kind_[kind]);
    }
    template <class M>
    M& add(std::unique_ptr<M> module) {
        M& found = *module;
        const std::size_t kind = kind_of<M>();
        if (kind >= by_kind_.size()) by_kind_.resize(kind + 1);
        by_kind_[kind] = &found;
        modules_.push_back(std::move(module));
        return found;
    }

    // Tells every part of the rules of something, in the order of modules.cpp.
    template <class Told>
    void tell(Told told) const {
        for (const auto& module : modules_) told(*module);
    }

    std::string title;
    Land land;
    Constructions built;
    Clock clock;
    Api api;
    // The game an action has this one go on as, on a map that has grown: whoever holds this one puts it in
    // its place once the action is over (gone_on).
    std::unique_ptr<Game> next;

private:
    Game(const Value& start, const Game* before);
    void begin_due(bool asking = true);
    void enter();

    // A number of its own for every kind of module there is.
    static std::size_t next_kind();
    template <class M>
    static std::size_t kind_of() {
        static const std::size_t kind = next_kind();
        return kind;
    }

    std::vector<std::unique_ptr<Module>> modules_;
    std::vector<Module*> by_kind_;
    std::vector<int> due_;  // months that turned and wait to begin
};

// Puts every part of the rules into a game, in the order their months are played (modules.cpp).
void add_modules(Game& game);

// After an action: puts the game this one goes on as in its place, where there is one.
void gone_on(std::unique_ptr<Game>& game);

}  // namespace rail
