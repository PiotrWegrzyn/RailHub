// What the windows do with the trains and their schedules.

#include <algorithm>

#include "../building/building.hpp"
#include "../money/money.hpp"
#include "../words.hpp"
#include "trains.hpp"

namespace rail {

namespace {

std::string trimmed(const std::string& text) {
    const auto from = text.find_first_not_of(" \t\n"), to = text.find_last_not_of(" \t\n");
    return from == std::string::npos ? "" : text.substr(from, to - from + 1);
}

std::size_t place_in(const Args& args, std::string_view name, std::size_t count) {
    const int at = args.integer(name);
    if (at < 0 || static_cast<std::size_t>(at) >= count) throw Wrong("There is no " + std::string(name) + " " + std::to_string(at));
    return static_cast<std::size_t>(at);
}

Stop& stop_in(Schedule& schedule, const Args& args) { return schedule.stops[place_in(args, "stop", schedule.stops.size())]; }

template <class T>
void carry(std::vector<T>& all, std::size_t from, std::size_t to) {
    T one = std::move(all[from]);
    all.erase(all.begin() + static_cast<std::ptrdiff_t>(from));
    all.insert(all.begin() + static_cast<std::ptrdiff_t>(to), std::move(one));
}

}  // namespace

void Trains::enter_actions(Api& api) {
    // Something changed about a schedule: its trains hear of it at once.
    const auto settled = [this](Schedule& schedule) {
        schedules_.settle(schedule);
        return done();
    };
    // Changing a refuelling stop the game put in sets them all by hand from then on.
    const auto by_hand = [this](Schedule& schedule, bool automatic) {
        if (automatic) schedules_.set_manual(schedule, true);
    };

    api.action("new_schedule", [this](const Args&) -> Value {
        Dict found = done();
        found.set("schedule", schedules_.make().name);
        return found;
    });
    api.action("rename_schedule", [this](const Args& args) -> Value {
        schedule_in(args).label = trimmed(args.text("label"));
        return done();
    });
    api.action("delete_schedule", [this](const Args& args) -> Value {
        return schedules_.remove(schedule_in(args)) ? done() : refused("Move or sell its trains first");
    });
    api.action("join_schedule", [this](const Args& args) -> Value {
        schedules_.join(train_in(args), schedule_in(args));
        return done();
    });
    api.action("hold_schedule", [this](const Args& args) -> Value {
        const std::string name = args.text("schedule", "");
        schedules_.held = name.empty() ? nullptr : &schedule_in(args);
        return done();
    });
    // Its page is open: what changed about the track since shows there at once.
    api.action("settle_schedule", [=, this](const Args& args) -> Value { return settled(schedule_in(args)); });
    api.action("set_refuelling", [this](const Args& args) -> Value {
        schedules_.set_manual(schedule_in(args), args.truth("by_hand"));
        return done();
    });

    api.action("add_stop", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        const Cell cell = args.cell("cell");
        if (built().station_at(cell) == nullptr) return refused("There is no station there");
        if (!schedule.stops.empty() && schedule.stops.back().cell == cell) return refused("It calls there already");
        schedule.stops.emplace_back().cell = cell;
        return settled(schedule);
    });
    api.action("remove_stop", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        const std::size_t at = place_in(args, "stop", schedule.stops.size());
        by_hand(schedule, schedule.stops[at].automatic);
        schedule.stops.erase(schedule.stops.begin() + static_cast<std::ptrdiff_t>(at));
        return settled(schedule);
    });
    api.action("move_stop", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        const std::size_t from = place_in(args, "from", schedule.stops.size()), to = place_in(args, "to", schedule.stops.size());
        // The arrows swap two neighbours; a stop dragged there stands among all the others.
        const bool dragged = args.truth("dragged", false);
        const std::size_t first = dragged ? 0 : std::min(from, to), last = dragged ? schedule.stops.size() - 1 : std::max(from, to);
        bool automatic = false;
        for (std::size_t k = first; k <= last; ++k) automatic |= schedule.stops[k].automatic;
        by_hand(schedule, automatic);
        carry(schedule.stops, from, to);
        return settled(schedule);
    });
    api.action("set_refuel_only", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        Stop& stop = stop_in(schedule, args);
        if (stop.refuel_only == args.truth("on")) return done();
        by_hand(schedule, stop.automatic);
        stop.refuel_only = args.truth("on");
        return settled(schedule);
    });

    api.action("add_car", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        const Engine& engine = schedules_.biggest_engine(schedule);
        const int asked = std::min(args.integer("generation", 0), rolling_.newest_generation(engine));
        if (!schedules_.add_car(engine, stop_in(schedule, args), {rail::named<Good>(args.text("good")), asked}))
            return refused("No more cars fit there");
        return settled(schedule);
    });
    api.action("copy_car", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        std::vector<Asked>& cars = stop_in(schedule, args).cars;
        const std::size_t at = place_in(args, "car", cars.size());
        if (static_cast<int>(cars.size()) >= Schedules::most_cars()) return refused("No more cars fit there");
        cars.insert(cars.begin() + static_cast<std::ptrdiff_t>(at) + 1, Asked(cars[at]));
        return settled(schedule);
    });
    api.action("remove_car", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        std::vector<Asked>& cars = stop_in(schedule, args).cars;
        cars.erase(cars.begin() + static_cast<std::ptrdiff_t>(place_in(args, "car", cars.size())));
        return settled(schedule);
    });
    api.action("move_car", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        std::vector<Asked>& cars = stop_in(schedule, args).cars;
        carry(cars, place_in(args, "from", cars.size()), place_in(args, "to", cars.size()));
        return settled(schedule);
    });
    api.action("clear_cars", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        stop_in(schedule, args).cars.clear();
        return settled(schedule);
    });
    api.action("take_too", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        Stop& stop = stop_in(schedule, args);
        const std::size_t car = place_in(args, "car", stop.cars.size());
        if (!rolling_.take_too(schedules_.biggest_engine(schedule), stop, car, rail::named<Good>(args.text("good")), false))
            return refused("That car can't take it too");
        return settled(schedule);
    });
    api.action("take_off", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        std::vector<Asked>& cars = stop_in(schedule, args).cars;
        Cargo& cargo = cars[place_in(args, "car", cars.size())].cargo;
        if (!cargo.mixed()) return refused("It takes nothing else");
        cargo = cargo.without(rail::named<Good>(args.text("good")));
        return settled(schedule);
    });
    api.action("wait_for_car", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        std::vector<Asked>& cars = stop_in(schedule, args).cars;
        cars[place_in(args, "car", cars.size())].wait = args.truth("on");
        return settled(schedule);
    });
    api.action("wait_for_all", [=, this](const Args& args) -> Value {
        Schedule& schedule = schedule_in(args);
        stop_in(schedule, args).wait_for_all(args.truth("on"));
        return settled(schedule);
    });

    api.action("buy_train", [this](const Args& args) -> Value {
        const Engine& engine = engine_named(args.text("engine"));
        Schedule* schedule = args.has("schedule") ? &schedule_in(args) : nullptr;
        if (const auto why = money().short_of(engine.price, "The " + engine.title)) return refused(*why);
        const Train* train = buy(engine, schedule);
        if (train == nullptr) return refused("The " + engine.title + " is not on sale");
        Dict found = done();
        found.set("train", train->name);
        found.set("price", engine.price);
        return found;
    });
    // The trains named in a list, in the order they were bought.
    const auto listed_in = [this](const Args& args) {
        std::vector<Train*> found;
        for (const auto& train : trains_)
            if (std::ranges::any_of(args["trains"].list(), [&](const Value& one) { return one.text() == train->name; }))
                found.push_back(train.get());
        return found;
    };
    api.action("sell_trains", [=, this](const Args& args) -> Value {
        for (Train* train : listed_in(args)) sell(*train);
        return done();
    });
    api.action("go_first", [this](const Args& args) -> Value {
        Train& train = train_in(args);
        if (!train.path) return refused("It stands at a station");
        train.first = true;
        return done();
    });
    api.action("rename_train", [this](const Args& args) -> Value {
        train_in(args).label = trimmed(args.text("label"));
        return done();
    });
    const auto swapped = [this](const std::vector<Train*>& trains, const Engine& engine) -> Value {
        int count = 0;
        double price = 0.0;
        for (Train* train : trains) {
            const double one = swap_price(*train, engine);
            if (!swap_engine(*train, engine)) continue;
            ++count;
            price += one;
        }
        if (count == 0) return refused("There isn't the cash for the " + engine.title);
        Dict found = done();
        found.set("price", price);
        found.set("trains", count);
        return found;
    };
    api.action("swap_engine", [=](const Args& args) { return swapped(listed_in(args), engine_named(args.text("engine"))); });
    api.action("swap_all_engines", [=, this](const Args& args) {
        const Engine& engine = engine_named(args.text("engine"));
        std::vector<Train*> found;
        for (const auto& train : trains_) {
            const std::vector<const Engine*> open = upgrades(*train->engine);
            if (std::ranges::find(open, &engine) != open.end()) found.push_back(train.get());
        }
        return swapped(found, engine);
    });
}

}  // namespace rail
