# Test plan

Run `make test` from repo root. C++ tests cover absence, healthy/no target, unhealthy, current/future/stale timestamps including exact 500 ms edge, 2/4/8 s thresholds, closing-speed minimum, negative speeds, competing target urgency, ties, duplicate IDs, range bounds, nonfinite values, excess targets, invalid config. Python tests exercise deterministic radar generation, geometry, range comparison, all eight scenarios through native engine, start-up absence, dropout/recovery, unhealthy/recovery, receding and multi-track, versioned capture validation and round-trip replay, injected misses/false detections, delivery latency/jitter, percentile metrics, malformed CLI and deterministic fuzz inputs. HTTP smoke tests validate routes, headers, parameter bounds and fault injection.

Run `make benchmark` for the repeatable 201-frame host CLI baseline. It includes process launch and text/JSON conversion, so its timing is not a real-time guarantee or an isolated C++ assessor benchmark. CI runs tests on Python 3.12 and 3.14 and invokes a short benchmark smoke run.

Manual dashboard acceptance:
1. Start lab, choose single/150 m and Run; play and scrub. Watch the state escalate then clear to **No detection**, not road clear.
2. Repeat at 25 m; observe later detection.
3. Select multiple; see separately numbered truth and measurement targets; examine priority ID.
4. Dropout: start shows fault, then restored frame; after 500 ms without fresh data see stale fault; recovery at 8 s.
5. Unhealthy: fault from 4 s to 8 s. Matching/receding with noise off should show no closing targets.
6. Pause/reset/seek; export JSON and inspect fields. Ensure timeline and frame age agree.

Future validation: sanitizers and coverage, coverage-guided parser fuzzing, packet loss and reordering, clock rollovers, false positives/negatives, accuracy against reference system, HIL, power, environmental and authorized controlled-course trials. Set acceptance thresholds using measured ground truth before trial. No public-road tests in this phase.


Phase 1C regression tests exercise all three release boundaries, immediate escalation, ID reordering and priority, repeated and conflicting timestamps, faults, expiry and nonclosing targets. Geometry checks compare the numerically differentiated range of a stationary object with its modeled radial speed while the bicycle changes speed and direction. The seeded boundary experiment checks the change in warning transitions. The noise-free clutter experiment checks agreement with the instantaneous ideal reference. For a manual comparison select “Near-threshold approach” and scrub the tracked, instantaneous measured and ideal states.

Fault recovery regressions cover unhealthy, invalid and malformed frames with old, equal and newer capture timestamps. Replay metrics tests cover concurrent targets, re-entry of a previously qualifying ID, nonuniform intervals, faults and an unwarned final sample.

## LD2451 offline reader checks

Run `python3 -m unittest discover -s tests -p test_ld2451.py -v` for the published three-target vector, signed speed and angle conversion, wire limits, short reads, adjacent reports, zero targets, empty input, truncation and malformed frames. Hardware timing, physical range and target identity need separate evidence.

For the USB bench monitor, test fragmented headers, malformed lengths, malformed
targets, leading/trailing bytes and recovery to the next valid report. Replay
both raw-only and timestamped captures. The 24 December away/return baseline
contains 1,370 bytes: 61 single-target reports, 30 zero-length packets and 33
unframed bytes. Direction agreement with physical motion remains unverified.

Direction regression on the 24 December both-direction walk: the first 29 target
reports (2–6 m outward) must decode as receding; the next 34 (return to 2 m)
as approaching. The earlier approach-only capture has 48 approaching reports.
Use the local bench mapping for these recordings; use the published convention
for the manual’s three-target example.

The offline LD2451 walk preset uses the three timestamped target-bearing bench
runs from 24 December. For each run, take differences of host receipt times for
consecutive target reports, breaking the sequence at non-target events. The
walk, approach and both-directions runs yielded 32, 46 and 63 intervals,
respectively, each with a median of 140 ms. The HTTP regression checks that
preset spacing, signed speed quantization and whole-metre observations reach
the native-engine replay path.

For the Mac bench display, replay a journalled walk, pause during a gap longer
than 500 ms and check that the stale state clears plotted targets. Step through
co-timed packets individually. Replay a raw-only file and check that only packet
stepping is available. With USB connected, run the dashboard recorder, compare
range and direction during an away/return walk, then replay the saved pair.

For the ESP32-S3 serial replay build, require a host timing journal and preserve
invalid and zero-length events at the recorded times. Build the image for
esp32s3. A later board check should compare the serial events with the timed Mac
replay, including the final end event and both directions of travel.

Run the BLE receiver with --verify using the both-direction walk. Check the
ordered event payloads, stale warning during the 17.870–19.404 s gap, receiver
initiated disconnect while displaying a target, and fresh measurements after
resubscription. Measure fault timing at the Mac receiver.
