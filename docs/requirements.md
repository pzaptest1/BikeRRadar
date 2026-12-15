# Requirements baseline — 0.1.0

Scope: virtual proof of concept to evaluate approach-warning logic, not a production safety system. All thresholds and hardware-independent targets are design proposals.

| ID | Phase 1 requirement | Acceptance |
|---|---|---|
| VR-001 | Portable assessment library | C++17 builds without ESP headers |
| VR-002 | Radar abstraction | fixed capacity 16 targets; positive closing m/s, range m, monotonic timestamp ms |
| VR-003 | Classify closing targets | nonclosing/slow targets excluded; smallest range/closing ratio prioritized |
| VR-004 | Report explicit unavailable state | absent, stale, unhealthy, future, invalid frames return fault |
| VR-005 | Support multiple reported track IDs | duplicate IDs rejected; deterministic tie break on smallest ID |
| VR-006 | Deterministic simulator | fixed-seed noise; 25/50/100/150 m synthetic cutoff; 6 scenarios |
| VR-007 | End-to-end replay | Python invokes compiled C++ CLI; result count matches input |
| VR-008 | Visual observability | road, tracks, frame age, priority target, state timeline, playback, JSON export |
| VR-009 | Local-first execution | no runtime dependencies beyond compiler/build tools and Python/standard browser; loopback |
| VR-010 | Regression coverage | core assertion tests plus Python integration and HTTP smoke tests |
| VR-011 | Reproducibility | Dockerfile/Compose, Make, optional CMake and VS Code tasks |
| VR-012 | Transparent limitations | hardware assumptions recorded; no clear-road claim |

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

No hysteresis, filtered track state, bearing, cyclist yaw, collision probability or persistent receiver state yet. A valid frame with no qualifying targets is not proof of an empty road. Future track association will require evidence and a changed data contract.

## Future objectives (not acceptance for v0.1.0)

- Evaluate reliable moving-platform vehicle detection at 100–150 m; characterize latency, false negatives and clutter by scenario.
- Explore secure rear-to-receiver wireless link, explicit watchdog and authenticated session/freshness.
- Separate lights from assessment failures and ensure appropriate lighting behavior under any fault.
- Target 10–15 h rear runtime subject to measured energy budget; consider endurance riding.
- Evaluate Wahoo ELEMNT ROAM v3 interoperability later; no ANT+ or BLE profile selected.
- Appropriately validated enclosure, radio, power, lighting and controlled-track acceptance before any road trial.
