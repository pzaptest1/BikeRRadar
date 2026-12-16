# Roadmap

| Phase | Work | Exit gate |
|---|---|---|
| 1A | frame contract, deterministic assessment, simple simulation, browser playback, tests | native build/test, documented limitations |
| 1B | versioned capture/replay, configurable scenarios, missed/false detections, latency/jitter, percentile warning metrics, deterministic CLI fuzz smoke test and Python-version CI | deterministic golden replay, fault-injection suite, baseline performance report |
| 1C | stateful tracking/Hysteresis, relative-angle geometry, stationary-clutter and bicycle motion model | comparison against ground truth with explicit error metrics |
| 2 | radar candidate study then bench evaluation; choose sensor from evidence | measured range and timestamp/sign/units, output schema, power and controlled target tests |
| 3 | ESP-IDF adapter, task scheduling, authenticated communication, receiver watchdog | target build, HIL/replay and secure protocol tests |
| 4 | safe power, independent light behavior, packaging and controlled-course validation | battery/thermal/RF/environmental review, operational risk acceptance |
| 5 | improve long-range tracking and power; compare against independent reference | measured sensitivity/false detections/latency by scenario |
| 6 | assess Wahoo integration and custom PCB | profile interoperability, legal/regulatory reviews and validated hardware |

Phase 1C is implemented in the virtual lab. The verification report records the synthetic comparison and the cost of retaining higher warnings near a threshold. Phase 2 has begun with a [manufacturer-documentation comparison](radar-candidates.md). Candidate selection and bench verification remain open.
