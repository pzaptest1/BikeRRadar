#include "threat.hpp"
#include <cmath>
namespace velo {
namespace {
Result fault(Reason reason) { Result r; r.reason=reason; return r; }
}
Result assess(const Frame* f, uint64_t now, const Config& c) noexcept {
    if (!std::isfinite(c.min_closing_mps) || c.min_closing_mps<=0 ||
        !std::isfinite(c.near_s) || !std::isfinite(c.high_s) || !std::isfinite(c.approach_s) ||
        !(0<c.near_s && c.near_s<c.high_s && c.high_s<c.approach_s) ||
        !std::isfinite(c.max_range_m) || c.max_range_m<=0 ||
        !std::isfinite(c.max_abs_speed_mps) || c.max_abs_speed_mps<c.min_closing_mps)
        return fault(Reason::invalid);
    if (!f) return fault(Reason::no_frame);
    if (!f->healthy) return fault(Reason::unhealthy);
    if (f->captured_ms>now) return fault(Reason::future);
    if (now-f->captured_ms>c.max_age_ms) return fault(Reason::stale);
    if (f->count>max_targets) return fault(Reason::invalid);
    Result r; r.state=State::no_detection; r.reason=Reason::none;
    for (std::size_t i=0; i<f->count; ++i) {
        const auto& t=f->targets[i];
        if (!t.id || !std::isfinite(t.range_m) || t.range_m<=0 || t.range_m>c.max_range_m ||
            !std::isfinite(t.closing_mps) || std::abs(t.closing_mps)>c.max_abs_speed_mps)
            return fault(Reason::invalid);
        for (std::size_t j=0; j<i; ++j)
            if (f->targets[j].id==t.id) return fault(Reason::invalid);
        if (t.closing_mps<c.min_closing_mps) continue;
        ++r.closing_count;
        const double time=t.range_m/t.closing_mps;
        if (r.time_s<0 || time<r.time_s || (time==r.time_s && t.id<r.target_id)) {
            r.time_s=time; r.target_id=t.id;
        }
    }
    if (!r.closing_count) return r;
    r.state = r.time_s<=c.near_s ? State::imminent :
              r.time_s<=c.high_s ? State::high :
              r.time_s<=c.approach_s ? State::approaching : State::detected;
    return r;
}
const char* name(State s) noexcept {
    switch(s) {
        case State::no_detection: return "NO_DETECTION";
        case State::detected: return "DETECTED";
        case State::approaching: return "APPROACHING";
        case State::high: return "HIGH";
        case State::imminent: return "IMMINENT";
        default: return "FAULT";
    }
}
const char* name(Reason r) noexcept {
    switch(r) {
        case Reason::none: return "none";
        case Reason::no_frame: return "no_frame";
        case Reason::unhealthy: return "unhealthy";
        case Reason::future: return "future";
        case Reason::stale: return "stale";
        default: return "invalid";
    }
}
}
