# Requirements baseline — 0.1.0

Scope: virtual proof of concept to evaluate approach-warning logic, not a production safety system. All thresholds and hardware-independent targets are design proposals.

| ID | Phase 1 requirement | Acceptance |
|---|---|---|
| VR-001 | Portable assessment library | C++17 builds without ESP headers |
| VR-002 | Radar abstraction | fixed capacity 16 targets; positive closing m/s, range m, monotonic timestamp ms |
| VR-003 | Classify closing targets | nonclosing/slow targets excluded; instantaneous priority uses smallest range/closing ratio |
| VR-004 | Report explicit unavailable state | absent, stale, unhealthy, future, invalid frames return fault |
| VR-005 | Support multiple reported track IDs | duplicate IDs rejected; deterministic tie break on smallest ID |
| VR-006 | Deterministic simulator | fixed-seed noise and fault injection; configurable duration/cadence; 25/50/100/150 m synthetic cutoff; 8 scenarios |
| VR-007 | Versioned end-to-end replay | schema-versioned capture; Python invokes compiled C++ CLI; result count matches input; unknown versions rejected |
| VR-008 | Visual observability | road, tracks, frame age, priority target, state timeline, playback, JSON export |
| VR-009 | Local-first execution | no runtime dependencies beyond compiler/build tools and Python/standard browser; loopback |
| VR-010 | Regression coverage | core assertion tests plus Python integration and HTTP smoke tests |
| VR-011 | Reproducibility | Dockerfile/Compose, Make, optional CMake and VS Code tasks |
| VR-012 | Transparent limitations | hardware assumptions recorded; no clear-road claim |
| VR-013 | Fault-injection metrics | deterministic missed/false detections and latency/jitter; truth-aligned missed/false counts and p50/p90/p95 warning metrics |
| VR-014 | Regression and fuzz coverage | golden capture, malformed-input fuzz smoke test, HTTP validation, CI on Python 3.12 and 3.14 |
| VR-015 | Performance baseline | repeatable host CLI batch report with environment and process overhead explicitly identified |
| VR-016 | Track warning level by reported ID across fresh captures | Escalate immediately, release with 0.4 s margin, discard missing/nonclosing IDs and require fresh valid evidence after a fault |
| VR-017 | Simulate relative angle and bicycle motion | Project world positions into the moving bicycle frame and compare radial closing speed with the numerical range derivative for stationary clutter |
| VR-018 | Compare tracked and instantaneous outputs with ideal synthetic inputs | Replay reports state changes, state disagreements, priority disagreements, fault duration, time above/below ideal and qualifying approaches never warned for both modes |

## Proposed assessment rules

Healthy frame age <=500 ms; positive closing speed >=0.5 m/s. The simple estimate is slant range divided by radial closing speed (seconds). A laterally offset vehicle may pass safely, and radial speed changes during a pass. This is an urgency proxy, not true collision time.

| Result | Criteria |
|---|---|
| NO_DETECTION | healthy valid frame, no qualifying closing target |
| DETECTED | estimate >8 s |
| APPROACHING | 4 < estimate <=8 s |
| HIGH | 2 < estimate <=4 s |
| IMMINENT | estimate <=2 s |
| FAULT | no frame, self-reported failure, stale/future time or invalid contents/config |

The table defines instantaneous severity and the entry thresholds for tracked severity. A tracked warning releases once the current estimate exceeds the corresponding threshold by more than 0.4 s. The tracked priority is the highest retained level, then the smallest current estimate, then the smallest ID. A healthy frame with no qualifying targets is never proof of an empty road.

## Phase 1B simulation limits

Capture schema `veloradar.capture` version 1 records synthetic truth, measured frames, monotonic sample times and the parameters used to generate them. Miss probability applies per in-range truth target; false-detection probability applies per generated frame. Latency and bounded jitter delay frame delivery while preserving capture timestamps. These are controllable simulation perturbations, not measured sensor distributions. Warning-delay percentiles compare first in-range truth with the first C++ assessment for that track. Range/closing percentiles remain urgency estimates, not collision-time predictions.

## Offline bench reader

The offline bench reader accepts aligned LD2451 v1.03 target report bytes and emits decoded measurements. Empty or malformed input must surface as an error. Persistent identity, acquisition time and health require independent evidence before these reports can feed tracked assessment.

## Future objectives (not acceptance for v0.1.0)

- Evaluate reliable moving-platform vehicle detection at 100–150 m; characterize latency, false negatives and clutter by scenario.
- Explore secure rear-to-receiver wireless link, explicit watchdog and authenticated session/freshness.
- Separate lights from assessment failures and ensure appropriate lighting behavior under any fault.
- Target 10–15 h rear runtime subject to measured energy budget; consider endurance riding.
- Evaluate Wahoo ELEMNT ROAM v3 interoperability later; no ANT+ or BLE profile selected.
- Appropriately validated enclosure, radio, power, lighting and controlled-track acceptance before any road trial.

Bench recording preserves raw bytes and host-monotonic read times, with optional
walking prompts. Bench replay must account for every byte, including partial
frames and malformed input. Keep undocumented zero-length packets visible.

For the project’s bench unit, interpret direction byte 01 as positive closing
and 00 as receding. Preserve the raw byte alongside the interpretation. Retain
the published convention for the reference reader and as a bench CLI option.

An offline synthetic measurement preset may use locally observed reporting
cadence and wire resolution. Its outputs must preserve separate continuous
truth and propagate the selected preset and timing in exported replay data.

The Mac bench display must show measured LD2451 reports during recording and
replay the same packets with host receipt timing when available. Quiet, stale,
invalid and zero-length input must be distinguishable from a zero-target report.

The initial ESP32-S3 bench firmware replays the journalled capture once per reset
over serial with its direction mapping, recorded elapsed times and fault events.

The BLE replay bench starts the recorded walk at subscription and carries each
complete event to the Mac. The receiver uses local monotonic receipt time to
expire target data after 500 ms and clears targets on link loss or an invalid
event. A new subscription must start a fresh replay.
