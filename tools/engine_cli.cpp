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
int main() {
    std::string line;
    while (std::getline(std::cin,line)) {
        std::istringstream in(line);
        uint64_t now=0;
        velo::Frame f;
        velo::Result r; r.reason=velo::Reason::invalid;
        std::string stamp, extra;
        unsigned health=0;
        if (unsigned_token(in,now) && in>>stamp) {
            if (stamp=="NONE" && !(in>>extra)) r=velo::assess(nullptr,now);
            else {
                std::istringstream ts(stamp);
                if (unsigned_token(ts,f.captured_ms) && unsigned_token(in,health) && health<=1 &&
                    unsigned_token(in,f.count) && f.count<=velo::max_targets) {
                    f.healthy=health==1;
                    bool ok=true;
                    for (std::size_t i=0;i<f.count;++i) {
                        auto& t=f.targets[i];
                        if (!unsigned_token(in,t.id) || !(in>>t.range_m>>t.closing_mps)) { ok=false; break; }
                    }
                    if (ok && !(in>>extra)) r=velo::assess(&f,now);
                }
            }
        }
        std::cout<<"{\"state\":\""<<velo::name(r.state)<<"\",\"reason\":\""<<velo::name(r.reason)
                 <<"\",\"target_id\":"<<r.target_id<<",\"time_s\":"<<std::setprecision(12)<<r.time_s
                 <<",\"closing_count\":"<<r.closing_count<<"}"<<std::endl;
    }
}
