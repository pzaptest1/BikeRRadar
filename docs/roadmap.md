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

## ESP32-S3 Bluetooth replay bench

Leave the radar unplugged and use the Mac as the Bluetooth Low Energy (BLE)
receiver before choosing a handlebar LCD. Use the local Desktop capture
`veloradar-both-away-20261224-150029.bin` and its `.bin.jsonl` timing file.

1. Have the ESP32-S3 replay the saved target updates over BLE using the recorded
   host intervals and the local unit’s direction mapping. Check that the Mac
   displays the confirmed outward leg (2 to 6 m, receding) and the return leg
   (back to 2 m, approaching).
2. Pause the updates while keeping BLE connected. Verify that the Mac expires
   the last target and displays **Radar unavailable**. Repeat by disconnecting BLE.
3. Record the observed time to show the fault and verify that the receiver
   resumes displaying targets when fresh reports arrive.

Completed on 28 December 2026 using the ESP32-S3 and Mac. The receiver matched
all 73 events. During the 17.870–19.404 s gap it flagged stale data after 505 ms;
a Chrome dashboard observation found the fault visible about 567 ms after
estimated receipt. A Mac-initiated disconnect cleared receiver state in 1.1 ms
from the request. A new subscription received its first target after 287.5 ms.
These are single-run observations. Abrupt radio loss remains unmeasured.

### Checkpoint and next bench session

The GOOUUU ESP32-S3 V3 currently runs the recorded-walk replay firmware.
Reset starts USB serial replay; subscribing over BLE starts a separate replay.
The [firmware guide](../firmware/README.md) contains the build and receiver
commands. The input recording, timing journal and original demo backup are
local files. Rebuilding this particular walk requires the recording and journal.

The next milestone is to receive live LD2451 reports on the ESP32-S3 and
display them on the Mac over BLE. First verify the power, logic levels and UART
connections for the exact boards. The current BLE receiver checks events against
a known recording; live input needs its own validation and freshness checks.
