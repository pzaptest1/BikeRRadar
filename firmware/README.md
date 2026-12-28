# ESP32-S3 bench replay

Build from the repository root on the Mac. The replay application emits one JSON
event per line on UART0 at 115200 baud, once per reset. The ms field is the
recorded Mac receipt time relative to capture start. The board schedules events
against elapsed time since replay start. It preserves invalid and zero-length
events. An end event marks the end of the recording.

Generate the input from the raw walk and its adjacent timing journal. Generated
data and binaries live under the ignored build directory. The resulting firmware
image contains the decoded walk.

```sh
mkdir -p build/ble
python3 -m simulator.firmware_replay \
  "$HOME/Desktop/veloradar-both-away-20261224-150029.bin" \
  build/ble/walk_events.inc

docker run --rm --network none \
  -v "$PWD/firmware/replay:/project:ro" \
  -v "$PWD/build/ble:/out" -w /project \
  espressif/idf:v5.5.2 idf.py -B /out \
  -D IDF_TARGET=esp32s3 -D SDKCONFIG=/out/sdkconfig build
```

This build uses Espressif's ESP-IDF 5.5.2 Docker image. Pull the image once
before the first offline build. The project uses the default UART console. The same firmware advertises a custom BLE replay service. A subscriber starts
a separate pass from the beginning, independent of the USB output.

Verified on 28 December 2026 with the both-direction walk. The ESP32-S3 build
passed its partition size check and all 73 event payloads were present in the
application image. Native and rebuilt Docker lab tests each passed 43 engine
assertions and 40 Python tests. After flashing, a reset and capture on the TTL port at 115200 baud reproduced all
73 expected JSON events in order. The Mac observed 19.994 seconds from the
first to the last event in that run.

## Mac Bluetooth receiver

From the repository root, enable Bluetooth and run the following commands.
The build's Python 3.12 virtual environment is local to this Mac.

```sh
build/serial-tools/bin/python -m pip install 'bleak>=1.1,<2'
build/serial-tools/bin/python -m simulator.ble_replay \
  "$HOME/Desktop/veloradar-both-away-20261224-150029.bin"
```

Open the [local BLE dashboard](http://127.0.0.1:8083). The receiver starts a
new subscription after each completed replay. Ctrl+C stops the receiver.
Add `--verify` to run one full comparison followed by a disconnect and a
reconnection test. Measured fault times refer to receiver state on the Mac.
This service exposes recorded bench data to a nearby subscriber without pairing.
Each notification begins with a little-endian 16-bit event index, 16-bit UTF-8
byte offset and one final-fragment flag byte, followed by part of the JSON event.
The Mac bounds reassembly and checks the result against the local recording.

The 28 December 2026 BLE bench run matched all 73 events on the Mac. The browser
displayed the outward and return legs, stale fault, cleared targets and restored
targets after a fresh report. See the [roadmap](../docs/roadmap.md) for observed
timings. Native and Docker runs each passed 43 engine assertions and 43 Python tests.
