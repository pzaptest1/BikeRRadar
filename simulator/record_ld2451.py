"""Record raw LD2451 serial bytes on macOS or Linux."""
import argparse
import json
import os
from pathlib import Path
import select
import sys
import tempfile
import termios
import time
import tty
from threading import Thread

from .bench_view import LiveView, dashboard

from .ld2451 import APPROACH_BYTE
from .ld2451_bench import LOCAL_MAP, StreamDecoder, show


# Seconds after recording starts. Markers describe instructions, not observed motion.
WALK = [(0, "Ready: walk away in 5 seconds"), (5, "Walk away"),
        (15, "Pause at the far end"), (25, "Return toward the radar"),
        (35, "Stay by the laptop")]


def record(radar, capture, journal, seconds, live, walk, direction_map=LOCAL_MAP, view=None):
    decoder = StreamDecoder(direction_map)
    prompts = iter(WALK if walk else ())
    prompt = next(prompts, None)
    start = time.monotonic()
    deadline = start + seconds
    status_due = start + 1
    last_packet = None

    def log(ms, kind, **fields):
        journal.write(json.dumps(dict(ms=ms, kind=kind, **fields)) + "\n")

    log(0, "direction-map", name=direction_map)
    print(f"Recording {seconds} seconds to {capture.name} (direction mapping: {direction_map})", flush=True)
    while (now := time.monotonic()) < deadline:
        elapsed_ms = int((now - start) * 1000)
        if prompt and now >= start + prompt[0]:
            print(f"{elapsed_ms / 1000:6.2f}s  {prompt[1]}", flush=True)
            log(elapsed_ms, "prompt", text=prompt[1])
            prompt = next(prompts, None)
        if live and now >= status_due:
            age = "waiting for first complete packet" if last_packet is None else (
                f"{now - last_packet:.1f} s since last complete packet")
            print(f"Link: {age}", flush=True)
            status_due = now + 1
        wake = min(deadline, status_due if live else deadline,
                   start + prompt[0] if prompt else deadline)
        if not select.select([radar], [], [], max(0, wake - time.monotonic()))[0]:
            continue
        data = os.read(radar.fileno(), 4096)
        received = time.monotonic()
        if not data:
            raise OSError("serial port disconnected")
        ms = int((received - start) * 1000)
        offset = capture.tell()
        capture.write(data)
        log(ms, "read", offset=offset, bytes=len(data))
        if live or view:
            for event in decoder.feed(data):
                if view:
                    view.update(event, ms)
                if live:
                    show(event, ms)
                if event["kind"] != "invalid":
                    last_packet = received
    if live:
        for event in decoder.feed(b"", final=True):
            show(event, None)
    log(int((time.monotonic() - start) * 1000), "end")
    print(f"Saved {capture.tell()} bytes to {capture.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port_device", metavar="port", help="USB serial device path")
    parser.add_argument("--seconds", type=int, default=60, help="capture duration (default 60)")
    parser.add_argument("--output", type=Path, help="new output file (default: a temporary file)")
    parser.add_argument("--dashboard", action="store_true", help="serve the live bench display on loopback")
    parser.add_argument("--port", type=int, default=8081, help="dashboard HTTP port")
    parser.add_argument("--live", action="store_true", help="display measurements and packet age")
    parser.add_argument("--walk", action="store_true", help="display timed away/pause/return prompts")
    parser.add_argument("--direction-map", choices=APPROACH_BYTE, default=LOCAL_MAP,
                        help="direction mapping for this unit (default: local-bench)")
    args = parser.parse_args()
    if args.walk and args.seconds < 36:
        parser.error("--walk needs at least 36 seconds")
    if args.seconds < 1:
        parser.error("--seconds must be positive")

    with open(args.port_device, "rb", buffering=0) as radar:
        previous = termios.tcgetattr(radar)
        try:
            tty.setraw(radar, termios.TCSANOW)
            settings = termios.tcgetattr(radar)
            settings[2] |= termios.CLOCAL | termios.CREAD
            settings[2] &= ~(termios.CSTOPB | getattr(termios, "CRTSCTS", 0))
            settings[4] = settings[5] = termios.B115200
            termios.tcsetattr(radar, termios.TCSANOW, settings)
            with (args.output.open("xb") if args.output else tempfile.NamedTemporaryFile(
                    prefix="veloradar-", suffix=".bin", delete=False)) as capture:
                with open(str(capture.name) + ".jsonl", "x") as journal:
                    view = LiveView(args.port_device, args.direction_map) if args.dashboard else None
                    server = dashboard(args.port, view.snapshot) if view else None
                    if server:
                        Thread(target=server.serve_forever, daemon=True).start()
                    try:
                        record(radar, capture, journal, args.seconds, args.live or args.walk,
                               args.walk, args.direction_map, view)
                    finally:
                        if server:
                            server.shutdown()
                            server.server_close()
        finally:
            termios.tcsetattr(radar, termios.TCSANOW, previous)


if __name__ == "__main__":
    try:
        main()
    except (OSError, termios.error) as exc:
        sys.exit(f"Capture failed: {exc}")
