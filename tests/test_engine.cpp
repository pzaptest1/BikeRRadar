#include "threat.hpp"
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <utility>
using namespace velo;
static int checks=0;
#define CHECK(x) do { ++checks; if (!(x)) { std::cerr << "FAIL line " << __LINE__ << ": " << #x << "\n"; std::exit(1); } } while(0)
int main() {
    Frame f{100,true,0,{}};
    CHECK(assess(nullptr,100).reason==Reason::no_frame);
    CHECK(assess(&f,100).state==State::no_detection);
    CHECK(assess(&f,99).reason==Reason::future);
    CHECK(assess(&f,600).state==State::no_detection);
    CHECK(assess(&f,601).reason==Reason::stale);
    f.healthy=false; CHECK(assess(&f,100).reason==Reason::unhealthy); f.healthy=true;
    f.count=1;
    for (auto pair : {std::pair<double,State>{81,State::detected},{80,State::approaching},{41,State::approaching},{40,State::high},{21,State::high},{20,State::imminent}}) {
        f.targets[0]={1,pair.first,10}; CHECK(assess(&f,100).state==pair.second);
    }
    f.targets[0]={1,25,-5}; CHECK(assess(&f,100).state==State::no_detection);
    f.targets[0].closing_mps=0.49; CHECK(assess(&f,100).state==State::no_detection);
    f.targets[0].closing_mps=0.5; CHECK(assess(&f,100).state==State::detected);
    f.count=2; f.targets[0]={1,25,5}; f.targets[1]={2,60,30};
    auto r=assess(&f,100); CHECK(r.target_id==2 && r.time_s==2 && r.closing_count==2);
    f.targets[1]={2,50,10}; CHECK(assess(&f,100).target_id==1);
    f.targets[1].id=1; CHECK(assess(&f,100).reason==Reason::invalid);
    f.targets[1]={2,0,10}; CHECK(assess(&f,100).reason==Reason::invalid);
    f.targets[1]={2,301,10}; CHECK(assess(&f,100).reason==Reason::invalid);
    f.targets[1]={2,10,std::numeric_limits<double>::infinity()}; CHECK(assess(&f,100).reason==Reason::invalid);
    f.targets[1]={2,std::numeric_limits<double>::quiet_NaN(),10}; CHECK(assess(&f,100).reason==Reason::invalid);
    f.count=max_targets+1; CHECK(assess(&f,100).reason==Reason::invalid);
    Config c; c.near_s=10; CHECK(assess(&f,100,c).reason==Reason::invalid);
    for (const auto& edge : {std::pair<double, State>{2, State::imminent},
                             {4, State::high}, {8, State::approaching}}) {
        Tracker tracker;
        Frame stream{0,true,1,{}};
        stream.targets[0] = {1, edge.first, 1};
        CHECK(tracker.update(&stream, 0).state == edge.second);
        stream.captured_ms = 100;
        stream.targets[0].range_m += 0.4;
        CHECK(tracker.update(&stream, 100).state == edge.second);
        stream.targets[0].range_m += 0.01;
        CHECK(tracker.update(&stream, 101).reason == Reason::invalid);
        stream.captured_ms = 102;
        CHECK(tracker.update(&stream, 102).state < edge.second);
        CHECK(tracker.update(&stream, 101).reason == Reason::invalid);
    }
    Tracker tracker;
    Frame stream{0,true,1,{}};
    stream.targets[0] = {1, 4, 1};
    CHECK(tracker.update(&stream, 0).state == State::high);
    stream.captured_ms = 501;
    stream.targets[0].range_m = 4.1;
    CHECK(tracker.update(&stream, 501).state == State::approaching);
    CHECK(tracker.update(nullptr, 502).reason == Reason::no_frame);
    stream.healthy = false;
    CHECK(tracker.update(&stream, 503).reason == Reason::unhealthy);
    std::cout<<checks<<" engine assertions passed\n";
}
