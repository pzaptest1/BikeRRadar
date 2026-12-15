#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace velo {
constexpr std::size_t max_targets = 16;
struct Target {
    uint32_t id;
    double range_m;        // Slant range, not longitudinal separation
    double closing_mps;    // Positive = range decreasing
};
struct Frame {
    uint64_t captured_ms{};
    bool healthy{};
    std::size_t count{};
    std::array<Target, max_targets> targets{};
};
// Hardware adapters must normalize units, sign and monotonic timestamps.
// No allocation, blocking or device-specific dependency in assessment.
class RadarSource {
public:
    virtual ~RadarSource() = default;
    virtual bool poll(Frame& frame) = 0; // false = no new frame
};
}
