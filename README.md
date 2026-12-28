# VeloRadar v0.1.0 — Virtual Lab

A research prototype for a bicycle-mounted rear-approach radar and smart tail light. Phase 1 is entirely synthetic. This repository contains portable C++17 assessment logic, a Python 3 simulator, a local dashboard and a test suite.

**Not a road safety device.** No actual radar, lighting, wireless link, batteries, ESP32 firmware or Wahoo integration has been validated. Never use the model's "No detection" as confirmation that a road is clear. Keep normal observation and an independent approved light.

## Run the dashboards on the Mac

| Dashboard | Port |
|---|---|
| Synthetic simulation | `8080` |
| Replay measured targets from a saved capture | `8081` |
| Display and record live USB radar targets | `8082` |

Run each command from the VeloRadar project directory. Each dashboard runs independently.
To view them side by side, use a separate terminal and browser tab for each.

### Synthetic simulation · port 8080

```sh
make lab
```

Open the [simulation dashboard](http://127.0.0.1:8080), choose a scenario, click
**Run scenario**, then **Play**. The **LD2451 walk** preset generates synthetic
targets using the observed walking-test cadence. This mode works without a radar or capture file.

### Measured targets from a recording · port 8081

```sh
python3 -m simulator.bench_view "$HOME/Desktop/veloradar-both-away-20261224-150029.bin" --port 8081
```

Open the [recorded capture dashboard](http://127.0.0.1:8081) and press **Play**.
To replay another walk, substitute its `.bin` path. Keep the adjacent `.bin.jsonl`
timing journal beside it for playback at recorded host receipt times. Drag the
slider to seek or use the arrows to inspect individual packets. A raw file
without a journal supports packet stepping with timing marked unknown.

### Measured targets from live USB · port 8082

Run `ls /dev/cu.*` before and after connecting the adapter. Replace
`/dev/cu.YOUR-ADAPTER` with the newly listed device and run the recorder on the Mac.
Choose a fresh output filename for each walk.

```sh
python3 -m simulator.record_ld2451 /dev/cu.YOUR-ADAPTER --dashboard --port 8082 \
  --seconds 60 --output "$HOME/Desktop/bench-walk.bin"
```

Open the [live target dashboard](http://127.0.0.1:8082) while it records.
The plot shows measured range horizontally and reported bearing vertically.
Choose a larger range scale for targets beyond 10 m. The table shows every
target in the report, its direction and signed closing speed. Slot numbers
apply to a single report. Reports older than 500 ms show as stale.

After 60 seconds the live server closes. To replay that walk in the same browser tab,
run the following command, reload the page and press **Play**.

```sh
python3 -m simulator.bench_view "$HOME/Desktop/bench-walk.bin" --port 8082
```

Use Ctrl+C in the corresponding terminal to stop a simulation or replay server.

## Run the synthetic simulation with Docker

Start Docker Desktop and run these commands from the `VeloRadar` directory.

| Task | Command |
|---|---|
| Start the simulation in the background | `docker compose up -d lab` |
| Check whether it is running | `docker compose ps` |
| Follow the logs | `docker compose logs -f lab` (Ctrl+C exits the log view) |
| Rebuild and start after code changes | `docker compose up -d --build lab` |
| Run the test suite | `docker compose run --rm lab make test` |
| Shut down gracefully and remove the project's containers and network | `docker compose down` |

Once started, open the [simulation dashboard](http://127.0.0.1:8080), choose a scenario and click **Run scenario**.

For a foreground session, run `docker compose up lab`. Press **Ctrl+C** in that
terminal to stop the simulation gracefully. You can then run `docker compose down`
to clean up the stopped container and network.

The first start builds the image and requires access to Docker Hub and Debian package repositories. Port 8080 is published only to loopback. See the [verification report](docs/verification.md) for the native and Docker test baseline.

## Native alternative (macOS / Linux)

Install a C++17 compiler, Make, Python 3.9+ and Git. On macOS, Xcode Command Line Tools provide Make and Clang; install Python separately if missing.

```sh
make test
make lab
```

Visit http://127.0.0.1:8080. Ctrl+C stops the server. Use a different port with `python3 -m simulator.server --port 8081` after `make all`.

Optional CMake build (CMake 3.16+):

```sh
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
python3 -m unittest discover -s tests -v
```

CMake configuration is supplied but not run in the delivery environment. Use Make for the verified path. For an alternate binary path set `VELORADAR_ENGINE` when running the simulator/server (CLI test expects build/engine_cli).

## Headless experiments

```sh
make all
python3 -m simulator.run --scenario multiple --range 150 > multi.json
python3 -m simulator.run --scenario dropout --range 25 --no-noise > fault.json
```

Scenarios: single, multiple, matching, empty, dropout, unhealthy, clutter and boundary. Each produces 201 frames at 10 Hz over 20 simulation seconds. The range selector represents an **idealized detection cutoff**, not a demonstrated sensor capability. A fixed seed gives repeatable synthetic noise. The dashboard is a playback of C++ results, not a JavaScript implementation of assessment logic.

Create an input-only capture and replay it through the C++ engine:

```sh
python3 -m simulator.run --scenario multiple --miss-probability 0.1 --false-detection-probability 0.05 --latency-ms 120 --jitter-ms 30 --capture-out /tmp/multiple-capture.json > /tmp/multiple-replay.json
python3 -m simulator.run --replay /tmp/multiple-capture.json > /tmp/multiple-replay-again.json
make benchmark
```

The capture is versioned JSON containing synthetic truth, measured frames and generation parameters. Miss/false-detection probabilities and delivery timing are simulation controls, not measured sensor behavior. Replay output includes capture-time-aligned miss/false-warning counts and nearest-rank p50/p90/p95 warning metrics. The benchmark includes host process and protocol overhead; it is not an embedded timing guarantee.

## LD2451 bench reader

Run the offline reader against Hi-Link’s three-target example. It works with Python alone.

```sh
python3 -m simulator.ld2451 --example
```

For an existing binary recording, run `python3 -m simulator.ld2451 --file /path/to/reports.bin`. Start the file at a target report header. Each complete report produces one JSON line with the radar’s approach alarm, target angles, ranges, directions, signed closing speeds in m/s and raw SNR values. The reader stops with an error on an empty file, malformed report or truncated final packet. A complete zero-target report produces an empty target list.

The published packet is a documentation example. Its records have no persistent target ID or acquisition timestamp. Physical radar measurements and assessment of hardware reports remain unverified. [Hi-Link serial protocol v1.03, tables 8–9](https://make.net.za/wp-content/datasheets/HLK%20LD2451%20Serial%20Communication%20Protocol%20v1.03.pdf#page=9)

To record one minute on your Mac, run `ls /dev/cu.*` before and after plugging in the USB adapter. Substitute the new port name below and run the command on the host.

```sh
python3 -m simulator.record_ld2451 /dev/cu.YOUR-ADAPTER
```

The recorder uses 115200 baud and prints the temporary binary file path and byte count. Use `--output PATH` to keep the bytes at a new path outside the repository. A zero-byte file means no bytes were received. A timed capture can start or end mid-report and may need alignment before offline decoding. The adjacent timing journal records when the Mac received each chunk of bytes.

## Phase 1C experiments

Choose **Near-threshold approach** in the dashboard to compare the tracked receiver with instantaneous measured and ideal synthetic states. **Bicycle weave and roadside clutter** models a moving bicycle, two fixed roadside objects and one overtaking vehicle.

Print the comparison for the repeatable noisy threshold scenario with:

```sh
make all
python3 -m simulator.run --scenario boundary | python3 -c 'import json, sys; print(json.load(sys.stdin)["metrics"]["comparison"])'
```

The comparison counts state changes, samples with a different state or priority ID from ideal truth, and fault samples over the whole replay. See [the verification report](docs/verification.md) for the measured stability/accuracy tradeoff.

## Git and Codex

```sh
git init
git add .
git commit -m "Initial VeloRadar v0.1.0 virtual lab"
git tag -a v0.1.0 -m "Phase 1 starter"
```

Set Git identity if prompted; no remote is required. Open Codex in VS Code and ask:
> Read AGENTS.md, docs/requirements.md, docs/architecture.md and docs/roadmap.md. Run make test (or Docker), summarize the architecture and propose the next small change for Phase 1. Do not select or buy radar hardware yet.

The ZIP contains no .git directory; initialize locally. VS Code tasks are provided for Make build, tests and local lab. Use the integrated terminal for Docker.

## Repository map

| Path | Purpose |
|---|---|
| components/radar/include/radar.hpp | Fixed-capacity frame model and RadarSource interface |
| components/threat_engine/ | Portable C++ assessor |
| tools/engine_cli.cpp | Host-only text protocol adapter |
| simulator/ | Ground truth, radar model, engine replay and server |
| web/ | Local dashboard, no CDN |
| tests/ | Core assertions and integration tests |
| docs/ | Requirements, architecture, threat model, assumptions, roadmap, test plan |
| hardware/ and firmware/ | Future integration boundaries; no physical design yet |
| Dockerfile, compose.yaml | Isolated host lab |
| AGENTS.md | Instructions for future Codex sessions |

See docs/verification.md for the actual delivery checks. No license is assigned; decide before public distribution.

### Live LD2451 bench monitor and walking test

From the project root on the Mac, substitute the adapter shown by `ls /dev/cu.*`:

```sh
python3 -m simulator.record_ld2451 /dev/cu.usbserial-14540 --walk --output "$HOME/Desktop/veloradar-walk-$(date +%Y%m%d-%H%M%S).bin"
```

The 60-second test shows range, reported direction, speed and time since the last
complete packet. Start beside the laptop with the stationary radar facing along
your path. At 5 seconds walk away, at 15 seconds pause, at 25 seconds return,
and at 35 seconds stay by the laptop. These are scheduled prompts, so a plain
`--live` run is also available for unscripted observations.

Replay with `python3 -m simulator.ld2451_bench "/path/to/capture.bin"`.
Keep the adjacent `.bin.jsonl` with the raw file. It records elapsed monotonic
milliseconds at host read completion, byte spans and displayed prompts. Packets
completed by the same read share a host receipt time. Sensor acquisition times
and actual movement times are unknown. Older raw captures replay in byte order
with unknown timing. Replay counts malformed/unframed bytes and labels zero-length
packets separately. A quiet serial link, a zero-length packet and a decoded
zero-target report are distinct observations.

The live monitor and bench replay default to `local-bench` for the project’s
tested LD2451. On this unit, raw direction 0x01 means approaching (positive
closing m/s) and 0x00 means receding (negative closing m/s). Both tools show
the selected mapping and each target’s raw direction byte. For another unit
using the manufacturer’s convention, pass `--direction-map published`.
New journals record the selected mapping; replay uses it unless overridden.
Raw files and older journals carry no unit identity and default to the local
bench mapping. The aligned reader and its protocol example use the published mapping.

### Offline walk-based measurement preset

The dashboard opens with **LD2451 walk** selected and optional synthetic noise
off. This preset uses a fixed 140 ms step, the median host interval between
adjacent target reports in each of three timestamped walks, and rounds
synthetic detections to whole metres and whole km/h. Rounding to nearest is a
model choice. Synthetic truth retains its precision. Playback and JSON export
use the selected interval. For batch runs use `python3 -m simulator.run --profile
ld2451-walk --no-noise` (on one line). No radar or capture files are needed.

The selected detection limit and vehicle trajectories are scenario assumptions.
The walks covered approximately 2–6 m and provided no independent range,
speed or acquisition-time reference. They do not establish vehicle detection
range, noise, latency or missed-detection rates. Quiet zero-length packets have
unknown meaning. The preset does not infer health or absence from them.
