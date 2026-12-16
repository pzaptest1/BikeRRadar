// Host-only adapter: one input record and one JSON result per line.
// Protocol: now_ms captured_ms healthy count [id range_m closing_mps]...
// For absent frame: now_ms NONE
#include "threat.hpp"
#include <iostream>
#include <sstream>
#include <string>
#include <iomanip>
#include <charconv>

template<typename T> bool unsigned_token(std::istringstream& in, T& out) {
    std::string s;
    if (!(in>>s)) return false;
    auto result=std::from_chars(s.data(),s.data()+s.size(),out);
    return result.ec==std::errc{} && result.ptr==s.data()+s.size();
}
int main(int argc, char** argv) {
    const bool tracked = argc == 2 && std::string(argv[1]) == "--tracked";
    const bool reference = argc == 2 && std::string(argv[1]) == "--reference";
    if (argc != 1 && !tracked && !reference) return 2;
    velo::Tracker tracker;
    auto evaluate = [&](const velo::Frame* frame, uint64_t now) {
        return tracked ? tracker.update(frame, now) : velo::assess(frame, now);
    };
    std::string line;
    while (std::getline(std::cin,line)) {
        std::istringstream in(line);
        uint64_t now=0;
        velo::Frame f;
        velo::Result r; r.reason=velo::Reason::invalid;
        std::string stamp, extra;
        unsigned health=0;
        bool parsed = false;
        std::optional<uint64_t> capture_time;
        if (unsigned_token(in,now) && in>>stamp) {
            if (stamp=="NONE" && !(in>>extra)) {
                parsed = true;
                r=evaluate(nullptr,now);
            }
            else {
                std::istringstream ts(stamp);
                const bool valid_stamp = unsigned_token(ts,f.captured_ms);
                if (valid_stamp && f.captured_ms <= now) capture_time = f.captured_ms;
                if (valid_stamp && unsigned_token(in,health) && health<=1 &&
                    unsigned_token(in,f.count) && f.count<=velo::max_targets) {
                    f.healthy=health==1;
                    bool ok=true;
                    for (std::size_t i=0;i<f.count;++i) {
                        auto& t=f.targets[i];
                        if (!unsigned_token(in,t.id) || !(in>>t.range_m>>t.closing_mps)) { ok=false; break; }
                    }
                    if (ok && !(in>>extra)) {
                        parsed = true;
                        r=evaluate(&f,now);
                    }
                }
            }
        }
        if (tracked && !parsed) r = tracker.reject(velo::Reason::invalid, capture_time);
        std::cout<<"{\"state\":\""<<velo::name(r.state)<<"\",\"reason\":\""<<velo::name(r.reason)
                 <<"\",\"target_id\":"<<r.target_id<<",\"time_s\":"<<std::setprecision(12)<<r.time_s
                 <<",\"closing_count\":"<<r.closing_count;
        if (reference) {
            std::cout << ",\"qualifying_ids\":[";
            bool first = true;
            if (r.closing_count) {
                velo::Frame single{f.captured_ms, true, 1, {}};
                for (std::size_t i = 0; i < f.count; ++i) {
                    single.targets[0] = f.targets[i];
                    if (!velo::assess(&single, now).closing_count) continue;
                    if (!first) std::cout << ',';
                    std::cout << single.targets[0].id;
                    first = false;
                }
            }
            std::cout << ']';
        }
        std::cout << "}" << std::endl;
    }
}
