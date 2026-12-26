// The trains and their schedules in a start: what tools/godot/parts/trains.py writes.

#include <array>

#include "trains.hpp"

namespace rail {

namespace {

constexpr std::array<const char*, 4> SHEDS = {"", "to shed", "in shed", "from shed"};

Shed shed_from(const std::string& name) {
    for (std::size_t k = 0; k < SHEDS.size(); ++k)
        if (name == SHEDS[k]) return static_cast<Shed>(k);
    throw Wrong("No train is " + name);
}

Value as_value(Point point) { return List{point.x, point.y}; }
Point point_from(const Value& read) { return {read[0].real(), read[1].real()}; }

Value as_value(const WayPtr& way, bool ridden = false) {
    if (!way) return {};
    return Dict{{"points", listed(way->points, [](Point one) { return as_value(one); })},
                {"speeds", ridden ? List() : listed(way->speeds, [](double one) { return one; })}};
}

WayPtr way_from(const Value& read) {
    if (read.is_null()) return nullptr;
    std::vector<Point> points;
    std::vector<double> speeds;
    for (const Value& one : read["points"].list()) points.push_back(point_from(one));
    for (const Value& one : read["speeds"].list()) speeds.push_back(one.real());
    return std::make_shared<const Way>(std::move(points), std::move(speeds));
}

template <class T>
Value or_null(const std::optional<T>& one) {
    return one ? Value(*one) : Value();
}

std::optional<Cell> cell_or_none(const Value& read) { return read.is_null() ? std::nullopt : std::optional(read.cell()); }

void move_points(Value& points, const Move& move) {
    for (Value& point : points.list()) point = as_value(move.point(point_from(point)));
}

// The point of a train's way that has this mark: its mark elsewhere is not that of the rounded one moved.
Point unrounded(Mark mark, const Train& train) {
    if (train.path)
        for (const Point& point : train.path->points)
            if (mark_of(point) == mark) return point;
    return mark.point();
}

Value as_value(const Car& car) {
    return Dict{{"good", name_of(car.good)},
                {"load", car.load},
                {"origins", rail::as_value(car.origins)},
                {"capacity", car.capacity},
                {"dining", car.dining},
                {"mix", car.mixed() ? rail::as_value(car.mix) : Value()},
                {"tare", car.tare},
                {"generation", car.generation},
                {"built", car.built}};
}

Car car_from(const Value& read) {
    Car car;
    car.good = rail::named<Good>(read["good"].text());
    car.load = read["load"].real();
    car.origins = parcels_from(read["origins"]);
    car.capacity = read["capacity"].real();
    car.dining = read["dining"].truth();
    if (!read["mix"].is_null()) car.mix = cargo_from(read["mix"]);
    car.tare = read["tare"].real();
    car.generation = static_cast<int>(read["generation"].integer());
    car.built = static_cast<int>(read["built"].integer());
    return car;
}

Value as_value(const Train& train, const Grid& grid, int version) {
    return Dict{
        {"name", train.name},
        {"label", train.label},
        {"engine", train.engine->name},
        {"stops", listed(train.stops, [](const Stop& one) { return rail::as_value(one); })},
        {"cars", listed(train.cars(), [](const Car& one) { return as_value(one); })},
        {"cars_length", train.cars_length()},
        {"heading", train.heading},
        {"called", train.called},
        {"arrivals", train.arrivals},
        {"waiting", train.waiting},
        {"queued", train.queued},
        {"loaded_at", or_null(train.loaded_at)},
        {"path", as_value(train.path)},
        {"came_by", as_value(train.came_by, true)},
        {"along", train.along},
        {"status", train.status},
        {"pace", train.pace},
        {"giving_way", train.giving_way != nullptr ? train.giving_way->name : ""},
        {"waited", train.waited},
        {"stood", train.stood},
        {"gave_way_to", listed(train.gave_way_to, [](const std::string& one) { return one; })},
        {"claims", listed(train.claims,
                          [&](const Claim& one) {
                              return List{grid.cell(one.pass.cell), as_value(one.pass.entry.point()), as_value(one.pass.exit.point()),
                                          one.pass.start, one.pass.end, one.soft, one.pass.lane};
                          })},
        {"claims_for_path", train.claims_for == train.path},
        {"cleared", train.cleared},
        {"asked", train.asked},
        {"lane", train.lane},
        {"laid", train.laid_for == version},
        {"stranded", train.stranded},
        {"first", train.first},
        {"platform_check", List{train.platform_check.first, train.platform_check.second}},
        {"leg_length", train.leg_length},
        {"reroute_marks", train.reroute_marks},
        {"reroute_waits", train.reroute_waits},
        {"sanded", train.sanded},
        {"platform", or_null(train.platform)},
        {"shed", SHEDS[static_cast<std::size_t>(train.shed)]},
        {"stall", train.stall},
        {"schedule", train.schedule != nullptr ? train.schedule->name : ""},
        {"taken", List{train.taken_from != nullptr ? train.taken_from->name : "", train.taken_version}},
        {"refuelling", train.refuelling},
        {"away", train.away},
        {"takings", train.takings},
        {"last_round", or_null(train.last_round)},
        {"leg", train.leg}};
}

Value as_value(const Schedule& schedule, const Schedules& all) {
    Dict rides;
    for (const auto& [stop, earned] : schedule.rides) rides.set(std::to_string(stop), earned);
    const bool shaped = schedule.shape == Schedule::shape_of(schedule.stops);
    Dict found = {{"name", schedule.name},
                  {"stops", listed(schedule.stops, [](const Stop& one) { return rail::as_value(one); })},
                  {"label", schedule.label},
                  {"manual", schedule.manual},
                  {"version", schedule.version},
                  {"problem", schedule.problem},
                  {"tank", schedule.tank},
                  {"shaped", shaped},
                  {"loaded", schedule.loading == Schedule::loading_of(schedule.stops)},
                  {"planned", schedule.planned_for == all.planned_key(schedule)},
                  {"rides", std::move(rides)},
                  {"rides_version", schedule.rides_version}};
    if (!shaped) found.set("shape", listed(schedule.shape, [](const auto& one) { return List{one.first, one.second}; }));
    return found;
}

}  // namespace

void Trains::load(const Dict& start) {
    const Value* found = start.find("trains");
    if (found == nullptr) return;
    const Value& read = *found;
    const Grid& grid = network_.grid();
    const auto whole_of = [](const Value& one) { return static_cast<int>(one.integer()); };
    asks_ = whole_of(read["asks"]);
    queue_ = whole_of(read["queue"]);
    bought_ = whole_of(read["bought"]);
    schedules_.set_made(whole_of(read["schedules_made"]));
    for (const Value& one : read["schedules"].list()) {
        auto schedule = std::make_unique<Schedule>();
        schedule->name = one["name"].text();
        for (const Value& stop : one["stops"].list()) schedule->stops.push_back(stop_from(stop));
        schedule->label = one["label"].text();
        schedule->manual = one["manual"].truth();
        schedule->version = whole_of(one["version"]);
        schedule->problem = one["problem"].text();
        schedule->tank = one["tank"].real();
        if (one["shaped"].truth())
            schedule->shape = Schedule::shape_of(schedule->stops);
        else if (const Value* shape = one.find("shape"))
            for (const Value& stop : shape->list()) schedule->shape.emplace_back(stop[0].cell(), stop[1].truth());
        if (one["loaded"].truth()) schedule->loading = Schedule::loading_of(schedule->stops);
        if (one["planned"].truth()) schedule->planned_for = schedules_.planned_key(*schedule);
        for (const auto& [stop, earned] : one["rides"].dict()) schedule->rides[std::stoi(stop)] = earned.real();
        schedule->rides_version = whole_of(one["rides_version"]);
        schedules_.kept(std::move(schedule));
    }
    // A way none runs: a train's claims for one it has left are dropped as it next moves, though it may
    // have none now.
    const auto gone = std::make_shared<const Way>(std::vector<Point>(), std::vector<double>());
    for (const Value& one : read["trains"].list()) {
        auto made = std::make_unique<Train>();
        Train& train = *made;
        train.name = one["name"].text();
        train.label = one["label"].text();
        train.engine = &engine_named(one["engine"].text());
        for (const Value& stop : one["stops"].list()) train.stops.push_back(stop_from(stop));
        std::vector<Car> cars;
        for (const Value& car : one["cars"].list()) cars.push_back(car_from(car));
        train.couple(std::move(cars), one["cars_length"].real());
        train.heading = whole_of(one["heading"]);
        train.called = one["called"].truth();
        train.arrivals = whole_of(one["arrivals"]);
        train.waiting = one["waiting"].real();
        train.queued = whole_of(one["queued"]);
        train.loaded_at = cell_or_none(one["loaded_at"]);
        train.path = way_from(one["path"]);
        train.came_by = way_from(one["came_by"]);
        train.along = one["along"].real();
        train.status = one["status"].text();
        train.pace = one["pace"].real();
        train.waited = one["waited"].real();
        train.stood = one["stood"].real();
        for (const Value& name : one["gave_way_to"].list()) train.gave_way_to.push_back(name.text());
        for (const Value& claim : one["claims"].list()) {
            Claim held;
            held.pass = {grid.flat(claim[0].cell()), claim[3].real(), claim[4].real(), mark_of(point_from(claim[1])),
                         mark_of(point_from(claim[2])), false, whole_of(claim[6])};
            held.soft = claim[5].truth();
            train.claims.push_back(held);
        }
        train.claims_for = one["claims_for_path"].truth() ? train.path : gone;
        train.cleared = one["cleared"].real();
        train.asked = whole_of(one["asked"]);
        train.lane = whole_of(one["lane"]);
        train.laid_for = one["laid"].truth() ? built().railway_version() : -1;
        train.stranded = one["stranded"].truth();
        train.first = one["first"].truth();
        train.platform_check = {one["platform_check"][0].real(), whole_of(one["platform_check"][1])};
        train.leg_length = one["leg_length"].real();
        train.reroute_marks = whole_of(one["reroute_marks"]);
        train.reroute_waits = whole_of(one["reroute_waits"]);
        train.sanded = one["sanded"].truth();
        train.platform = cell_or_none(one["platform"]);
        train.shed = shed_from(one["shed"].text());
        train.stall = whole_of(one["stall"]);
        train.schedule = schedules_.named(one["schedule"].text());
        train.taken_from = schedules_.named(one["taken"][0].text());
        train.taken_version = whole_of(one["taken"][1]);
        train.refuelling = one["refuelling"].real();
        train.away = one["away"].real();
        train.takings = one["takings"].real();
        if (!one["last_round"].is_null()) train.last_round = one["last_round"].real();
        train.leg = one["leg"].real();
        trains_.push_back(std::move(made));
    }
    number_trains();
    std::size_t k = 0;
    for (const Value& one : read["trains"].list()) trains_[k++]->giving_way = named(one["giving_way"].text());
}

// Every way over the track is looked at again there, and trains take the track they hold anew.
void Trains::moved(Dict& saved, const Move& move) const {
    Dict& kept = saved["trains"].dict();
    for (Value& schedule : kept["schedules"].list()) schedule.dict().set("planned", false);
    std::size_t k = 0;
    for (Value& one : kept["trains"].list()) {
        const Train& now = *trains_[k++];
        Dict& train = one.dict();
        List& claims = train["claims"].list();
        for (std::size_t c = 0; c < claims.size(); ++c) {
            const Pass& pass = now.claims[c].pass;
            // Track held lies on the railway's own cells: on squares small ones, which move so many times as far.
            const Cell held = network_.grid().cell(pass.cell);
            const int fine = network_.grid().fine();
            claims[c].list()[0] = Cell{held.row + move.rows * fine, held.col + move.cols * fine};
            claims[c].list()[1] = as_value(move.point(unrounded(pass.entry, now)));
            claims[c].list()[2] = as_value(move.point(unrounded(pass.exit, now)));
        }
        for (const char* way : {"path", "came_by"})
            if (Value& points = train[way]; points) move_points(points.dict()["points"], move);
        train.set("claims_for_path", false);
        train.set("laid", false);
    }
}

void Trains::save(Dict& start) const {
    start.set("trains",
              Dict{{"asks", asks_},
                   {"queue", queue_},
                   {"bought", bought_},
                   {"schedules_made", schedules_.made()},
                   {"schedules", listed(schedules_.all(), [&](const auto& one) { return as_value(*one, schedules_); })},
                   {"trains", listed(trains_, [&](const auto& one) {
                        return as_value(*one, network_.grid(), built().railway_version());
                    })}});
}

}  // namespace rail
