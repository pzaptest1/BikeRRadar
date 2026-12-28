"""Prepare a timed LD2451 walk for the ESP32-S3 serial replay bench."""
import argparse
import json
from pathlib import Path

from .ld2451_bench import capture_events


def replay_rows(path):
    if not Path(str(path) + ".jsonl").is_file():
        raise ValueError("firmware replay requires a timing journal")
    for ms, event in capture_events(path):
        if ms > 0xffffffff:
            raise ValueError("elapsed milliseconds exceed the firmware time field")
        if event["kind"] != "prompt":
            yield ms, event


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    lines = []
    for ms, event in replay_rows(args.capture):
        payload = json.dumps(dict(ms=ms, **event), separators=(",", ":"))
        lines.append(f"    {{{ms}u, {json.dumps(payload)}}},\n")
    args.output.write_text("".join(lines))


if __name__ == "__main__":
    main()
