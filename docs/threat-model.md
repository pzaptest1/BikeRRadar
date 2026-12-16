# Security & operational threat model (initial)

Assets: credible/available alerts, integrity/freshness of radar data and configuration, safe independent lighting, firmware integrity, battery state, rider privacy.

Trust boundaries: physical RF environment -> sensor; sensor -> MCU; rear -> receiver; firmware/build pipeline; local lab -> browser. Physical spoofing, reflections and RF jamming may defeat a sensor independently of cryptography.

| Threat / failure | Impact | Phase 1 treatment | Future mitigation / verification |
|---|---|---|---|
| Missing/stale data or frozen sensor | False reassurance | explicit absent/stale fault | watchdog, health and freshness evidence; frozen-frame tests |
| Malformed/out-of-range frame | misleading output or memory error | bounds, finite values, unique IDs, fault | fuzz parser, bounded binary decoding, sanitizers |
| Incorrect sign/units/time origin | reversed or misclassified approach | explicit SI contract, future timestamp rejection | adapter golden vectors, clock provenance |
| False detections, occlusion, multiple tracks | missed or distracting alerts | synthetic misses/false detections, moving bicycle and stationary objects, per-ID hysteresis | characterize moving-platform scenarios, measure false-negative rate |
| Replay/forgery on link | suppressed or fabricated warnings | no link implemented | authenticated encryption, unique keys/session nonce, sequence/expiry, replay tests |
| Jamming or disconnect | missing notifications | stale radar scenario only | receiver link watchdog, conspicuous unavailable alert |
| Firmware tampering / dependency compromise | arbitrary behavior | no external runtime packages, reproducible seed | signed updates, secure boot, rollback control, SBOM, provenance |
| Flash/buzzer stuck or power loss | loss of visibility/distraction | not implemented | independent light fallback, electrical protections, validated output limits |
| Physical tampering, water ingress | sensor or power failure | not implemented | sealed mechanical design/inspection and environmental tests |
| Developer server exposed | DoS or unintended access | default localhost, allowlisted routes, no external scripts | don't expose, input budget/rate limits if deployment changes |
| Capture privacy | leakage of location/activity | synthetic only | minimize capture, retention/access policy before real logs |

Residual risks: healthy but inaccurate data can appear valid; a fault cannot establish how safe a road is; the synthetic geometry and injected misses do not characterize real clutter or interference. Reassigned IDs and hysteresis can sustain an incorrect warning. Lab HTTP lacks authentication, rate limiting and production-grade hardening. No wireless controls, secure boot, diagnostics or independent lighting are implemented. Security decisions must be reviewed before any physical build.
