// What the map shows of the trains: every engine, tender and car out on the track where it stands, by
// how it looks, and the signals beside the blocks with their arms up or down.
#pragma once

#include <map>
#include <string>
#include <vector>

#include "../api.hpp"
#include "riding.hpp"

namespace rail {

class Trains;

class Shown {
public:
    explicit Shown(Trains& trains);

    void enter(Api& api);
    void forget(const Train& train);

private:
    struct Part {
        int look;
        double middle, half;  // metres behind the train's front, and long
        bool backwards;
    };
    struct Body {
        std::vector<long> made_of;
        std::vector<Part> parts;
        std::vector<std::pair<double, double>> places;
    };
    // A part of a train as it was last shown, for finding what is under the pointer.
    struct Seen {
        const Train* train;
        double x, y, way_x, way_y, half, up;
    };
    // What a train was doing as it was last listened to.
    struct Heard {
        bool moving;
        int arrivals;
        double load;
    };
    struct Mast {
        double x, y, up, way_x, way_y;
        bool guided;
        std::vector<std::pair<int, Mark>> guards;  // the blocks it stands before, by cell and where they begin
        int since = 0;  // the state of the track it has stood so from
        bool gone = false;
    };

    const Body& body(const Train& train);
    int look(const std::string& key, Dict about);
    Value drawn(const Args& args);
    Value looks_from(int first);
    Value under(const Args& args) const;
    Value ridden();
    Value sounds();
    const std::vector<Mast>& masts();
    void put_up(std::vector<Mast> now);
    Value told(int seen);
    Value clear();

    Trains& trains_;
    Riding rails_, guideways_;
    std::map<const Train*, Body> bodies_;
    std::map<std::string, int> known_;
    std::vector<Dict> looks_;
    std::vector<Seen> seen_;
    std::map<const Train*, Heard> heard_;
    std::vector<Mast> masts_;
    int masts_for_ = -1;
};

}  // namespace rail
