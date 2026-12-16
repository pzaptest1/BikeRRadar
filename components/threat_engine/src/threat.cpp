#include "threat.hpp"
#include <cmath>
namespace velo {
namespace {
Result fault(Reason reason) { Result r; r.reason=reason; return r; }
State warning_level(double time, const Config& config, State prior = State::no_detection) noexcept {
    constexpr double release_margin_s = 0.4;
    const auto within = [&](State level, double entry_s) {
        return time <= entry_s + (prior >= level ? release_margin_s : 0.0);
    };
    if (within(State::imminent, config.near_s)) return State::imminent;
    if (within(State::high, config.high_s)) return State::high;
    if (within(State::approaching, config.approach_s)) return State::approaching;
    return State::detected;
}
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
    r.state = warning_level(r.time_s, c);
    return r;
}
Result Tracker::reject(Reason reason, std::optional<uint64_t> captured_ms) noexcept {
    levels_ = {};
    if (have_frame_ && (!captured_ms || *captured_ms < previous_.captured_ms))
        captured_ms = previous_.captured_ms;
    if (captured_ms && (!recover_after_ms_ || *captured_ms > *recover_after_ms_))
        recover_after_ms_ = captured_ms;
    return fault(reason);
}

Result Tracker::update(const Frame* frame, uint64_t now_ms) noexcept {
    auto result = assess(frame, now_ms, config_);
    if (now_ms < last_now_ms_) {
        return reject(Reason::invalid);
    }
    last_now_ms_ = now_ms;
    if (result.state == State::fault) {
        if (frame && frame->captured_ms <= now_ms)
            return reject(result.reason, frame->captured_ms);
        return reject(result.reason);
    }
    if (recover_after_ms_ && frame->captured_ms <= *recover_after_ms_)
        return reject(Reason::invalid);
    if (have_frame_ && frame->captured_ms < previous_.captured_ms) {
        return reject(Reason::invalid);
    }
    if (have_frame_ && frame->captured_ms == previous_.captured_ms) {
        bool identical = frame->count == previous_.count;
        for (std::size_t i = 0; identical && i < frame->count; ++i) {
            const auto& a = frame->targets[i];
            const auto& b = previous_.targets[i];
            identical = a.id == b.id && a.range_m == b.range_m && a.closing_mps == b.closing_mps;
        }
        if (!identical) {
            return reject(Reason::invalid);
        }
    }
    if (have_frame_ && frame->captured_ms - previous_.captured_ms > config_.max_age_ms)
        levels_ = {};

    std::array<State, max_targets> next{};
    result.state = State::no_detection;
    result.time_s = -1;
    result.target_id = 0;
    for (std::size_t i = 0; i < frame->count; ++i) {
        const auto& target = frame->targets[i];
        if (target.closing_mps < config_.min_closing_mps) continue;
        State prior = State::no_detection;
        for (std::size_t j = 0; j < previous_.count; ++j)
            if (previous_.targets[j].id == target.id) prior = levels_[j];
        const double time = target.range_m / target.closing_mps;
        const auto level = warning_level(time, config_, prior);
        next[i] = level;
        if (level > result.state || (level == result.state &&
            (time < result.time_s || (time == result.time_s && target.id < result.target_id)))) {
            result.state = level;
            result.time_s = time;
            result.target_id = target.id;
        }
    }
    levels_ = next;
    recover_after_ms_.reset();
    previous_ = *frame;
    have_frame_ = true;
    return result;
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
