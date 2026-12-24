# Phase 1C fault recovery and warning metrics — 16 December 2026

Native `make test` and `docker compose run --rm lab make test` after `docker compose build --pull=false` each passed 43 C++ assertions and 29 Python tests. The regression replays a healthy capture at 100 ms after a faulted capture at 200 ms. The receiver stays in fault for replays captured at 100 or 200 ms and accepts a valid capture at 201 ms.

On the boundary replay below, time above ideal was 7.4 s instantaneous and 13.2 s tracked. Both spent 0.3 s below ideal and warned on the single qualifying approach. The dropout replay recorded 4.0 s unavailable in both modes. With all detections suppressed on the single-vehicle replay, both modes counted one qualifying approach and one unwarned approach.

# Phase 1C verification — 16 December 2026

Native `make test` passed with 43 C++ assertions and 27 Python tests. Rebuilt the Docker image with `docker compose build --pull=false` and ran `docker compose run --rm lab make test`. The same suites passed in the rebuilt image. The suites include the original v1 golden capture, tracker and geometry regressions, all eight scenarios and loopback HTTP tests.

A local headless Chrome smoke test selected both new scenarios, scrubbed all 201 boundary samples, observed differing instantaneous and tracked states, found vehicle #3 in the clutter measurement table and confirmed the visible stale fault during dropout. Visual layout and real hardware remain unverified.

The table uses seed 7, measurement noise enabled, a 150 m cutoff, 100 ms cadence and 201 samples. Each row compares the two C++ modes on identical measurements. The reference is instantaneous C++ assessment of ideal in-range truth at the time of display. State disagreements include unavailable samples. A change counts any transition between adjacent displayed states.

| Scenario | State changes, instant / tracked | Samples disagreeing with reference, instant / tracked | Tracked fault samples |
|---|---:|---:|---:|
| Near-threshold approach | 80 / 29 | 77 / 135 | 0 |
| Bicycle weave and roadside clutter | 4 / 4 | 1 / 1 | 0 |
| Multiple vehicles | 7 / 7 | 2 / 2 | 0 |
| Radar frame dropout | 7 / 7 | 40 / 40 | 40 |

The 0.4 s release margin reduced flicker on the boundary trajectory and sustained higher warnings longer. On that dataset both modes disagreed with the reference priority ID on six samples. The margin is an experimental choice. Truth labels describe the synthetic assessment rules and provide no real-world safety validation.

# Phase 1B verification — 15 December 2026

Verified in the current macOS workspace:
- `make test`: C++17 build with warnings as errors, 24 engine assertions, and 24 Python unittest tests passed (Python 3.14.7).
- `docker compose build`: image built successfully using `python:3.12-slim-trixie`; its embedded C++ and Python test suites passed.
- `docker compose run --rm lab make test`: 24 engine assertions and 24 Python tests passed in the Docker lab (Python 3.12).
- `make benchmark`: 201-frame `multiple` scenario, 25 repeats; p50/p90/p95 host CLI replay wall time was 13.423/24.086/25.686 ms. Full details and caveats are in `performance-baseline.md`.
- The Docker Compose port remains loopback-bound as configured in `compose.yaml`.

Expected HTTP error response objects are explicitly closed in tests; the focused native HTTP suite passes without `ResourceWarning`s.

Not verified in this baseline:
- JavaScript syntax: `node --check web/app.js` could not run because Node.js is not installed in this environment.
- The GitHub Actions matrix (configured for Python 3.12 and 3.14) has not been dispatched from this workspace; CMake and full browser-rendered UI interaction/layout also remain unverified.
- Any real radar characteristics, physical system, RF/lighting regulatory compliance, weather resistance, battery endurance, or Wahoo compatibility.

## LD2451 offline reader · 17 December 2026

Native `make test` passed with 43 engine assertions and 33 Python tests. The example CLI decoded the three published targets. The binary file CLI decoded consecutive packets and reported a truncated second packet at byte 27 with a nonzero exit. Once Docker Desktop was ready, `docker compose build lab` and `docker compose run --rm lab make test` both passed with 43 engine assertions and 33 Python tests, including the four LD2451 reader tests. Physical sensor output and live USB capture remain unverified.

The USB capture command was subsequently tested with a pseudo-terminal. All 256 byte values were preserved, and retrying with the same output path preserved the existing file. Native `make test` and `docker compose run --rm lab make test` after rebuilding the image both passed with 43 C++ assertions and 34 Python tests. A physical adapter and radar are still needed for bench verification.

## LD2451 live bench checkpoint · 24 December 2026

The Mac received serial reports from the stationary radar through its USB
adapter. With both directions enabled, the helper-confirmed outward walk yielded
29 reports with direction byte 0x00 and increasing range (2–6 m). The return
leg yielded 34 reports with 0x01 and decreasing range. The separate approach
capture yielded 48 reports with 0x01. Replay verified the local mapping and
signed closing speeds against both captures. Raw capture files stay local.

Native `make test` and `docker compose run --build --rm lab make test` each
passed 43 C++ assertions and 37 Python tests. Timing reflects host receipt.
The meaning of zero-length packets, sensor acquisition time, physical speed
accuracy and applicability of this direction mapping to other units remain open.
