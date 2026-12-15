# Architecture

```mermaid
flowchart LR
    V[Vehicle truth] --> R[Synthetic radar model]
    R --> F[Normalized Frame]
    F --> CLI[Host CLI adapter]
    CLI --> E[Portable C++ assessment]
    E --> CLI
    CLI --> P[Python replay]
    V --> P
    P --> H[Loopback HTTP JSON]
    H --> UI[Browser replay]
```

## Boundaries

- Ground truth: constant longitudinal velocities and fixed lateral displacement; moving cyclist is reference. Radar: simple slant range, radial speed, cutoff, Gaussian noise, idealized rear field of view. No radar signal processing or antenna physics.
- RadarSource::poll(Frame&) reserved for hardware adapter. False means no new frame; application retains latest frame and passes current monotonic time on every assessment. Python mirrors that contract in replay. Captured timestamps must be mapped to the same clock domain (never compare two independent device clocks directly).
- Frame has a healthy flag, timestamp and fixed-size array. IDs must be nonzero/unique; range finite and within (0,300] m; signed closing speed finite and magnitude <=100 m/s. These are conservative input-domain defaults, not sensor limits. Any invalid target faults the complete frame. The engine returns state, reason, count, priority ID and range/closing estimate; no transport assumptions.
- Stateless assessment does not extrapolate old measurements or infer hazard from untracked objects. It immediately evaluates each valid input; accepts timestamp age up to 500 ms inclusive. A future receiver needs sequencing, session identity and independent stale-link watchdog. No packet serialization is provided here.
- Host CLI record: ASCII whitespace-separated `now_ms capture_ms healthy count id range_m closing_mps ...` or `now_ms NONE`. One JSON line out: state, reason, target_id (0 means absent), time_s (-1 means unavailable), closing_count. The host-only parser rejects negative integers, trailing input, bad count or malformed numeric fields. This is a local test protocol, **not** a production wire protocol. Input line size is not bounded; CLI is trusted-local only.
- Python batches synthetic samples into one CLI process with a 10-second timeout. JSON results attached to truth, measured frame and clock. The UI replays these results only.
- Local Python threaded HTTP server allows fixed static resources and scenario parameters only; no arbitrary shell command, file access or upload. It is not hardened for public access.

## Phase 1B capture and experiment path

- `veloradar.capture` schema version 1 stores generator metadata plus samples containing truth, the captured frame (or no frame), sample time and dropout status. Validation rejects unknown versions, malformed fields, nonfinite numbers and out-of-order sample times before replay. Captures contain simulator inputs only; replay assessments and derived metrics are added to a separate output object.
- `python3 -m simulator.run --capture-out PATH` writes a capture; `--replay PATH` validates it and sends its frames through the compiled C++ CLI. The assessment algorithm remains exclusively in C++.
- Miss probability is applied independently to in-range synthetic targets. False detections use reserved synthetic IDs and are never inserted into truth. Latency plus seeded bounded jitter changes frame delivery time; the measurement's original capture timestamp is retained so the existing stale-frame rule can be exercised. No packet loss, reordering guarantee or sensor distribution is claimed.
- Metrics compare detections with ground truth at the measurement's capture time. They report missed target samples, false detection samples, false warning samples, nearest-rank p50/p90/p95 warning delay and range-over-closing estimates. They are synthetic dataset diagnostics, not safety or real-world accuracy claims.
- `make benchmark` measures repeated 201-frame host CLI batches, including process startup and text/JSON conversion. Results are machine/runtime-specific and do not establish embedded deadlines or core-only timing.

## Future embedded architecture (not implemented)

Radar adapter -> acquisition task -> frame normalization -> assessment -> output policy -> lighting driver / authenticated transport -> receiver watchdog and display. Hardware clock, diagnostics, power measurement and supervisor interfaces belong outside portable engine. Avoid raw C struct serialization. Versioned fixed-width encoding, bounded decode, authentication, session identity, sequence/expiry, key provisioning and recovery require dedicated design. Capture/replay harness should support real sampled frames with provenance and privacy review.

## Key decisions

C++17 rather than Arduino sketch; Python standard library rather than Flask; native process bridge rather than a duplicated Python calculation. Native simulation is the first layer; MCU emulation (QEMU if target and peripheral support are adequate) comes later. Radar abstraction intentionally avoids committing to ESP32 or a sensor vendor. No device drivers or hardware firmware stub presented as working firmware.
