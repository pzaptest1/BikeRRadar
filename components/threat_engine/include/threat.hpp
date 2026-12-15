#pragma once
#include "radar.hpp"
namespace velo {
enum class State { no_detection, detected, approaching, high, imminent, fault };
enum class Reason { none, no_frame, unhealthy, future, stale, invalid };
struct Result {
    State state{State::fault};
    Reason reason{Reason::no_frame};
    uint32_t target_id{};
    double time_s{-1}; // -1 = unavailable
    std::size_t closing_count{};
};
struct Config {
    uint64_t max_age_ms{500};
    double min_closing_mps{0.5};
    double near_s{2}, high_s{4}, approach_s{8};
    double max_range_m{300}, max_abs_speed_mps{100};
};
Result assess(const Frame* frame, uint64_t now_ms, const Config& cfg = {}) noexcept;
const char* name(State state) noexcept;
const char* name(Reason reason) noexcept;
}
