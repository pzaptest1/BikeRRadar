"""Replay an LD2451 bench capture, including host receipt times when available."""
import argparse
from collections import Counter
import io
import json
from itertools import chain
from pathlib import Path

from .ld2451 import APPROACH_BYTE, HEADER, TAIL, read_reports


LOCAL_MAP = "local-bench"


class StreamDecoder:
    def __init__(self, direction_map=LOCAL_MAP):
        if direction_map not in APPROACH_BYTE:
            raise ValueError(f"unknown direction mapping: {direction_map}")
        self.direction_map = direction_map
        self.buffer = bytearray()
        self.offset = 0

    def feed(self, data, final=False):
        self.buffer.extend(data)
        events = []
        buf = self.buffer
        while buf:
            header = buf.find(HEADER)
            if header != 0:
                size = header if header > 0 else len(buf)
                if header < 0 and not final:
                    for keep in range(min(len(buf), len(HEADER) - 1), 0, -1):
                        if buf.endswith(HEADER[:keep]):
                            size -= keep
                            break
                if not size:
                    break
                event = {"kind": "invalid", "reason": "unframed bytes"}
            else:
                length = int.from_bytes(buf[4:6], "little")
                size = 10 + length
                error = None
                if len(buf) >= 6 and length and (length < 2 or length > 1277 or (length - 2) % 5):
                    error = "invalid length"
                elif length and len(buf) >= 7 and length != 2 + 5 * buf[6]:
                    error = "inconsistent target count"
                elif len(buf) < size:
                    if not final:
                        break
                    error = "truncated packet"
                elif buf[size - 4:size] != TAIL:
                    error = "invalid tail"
                if error:
                    size = 1
                    event = {"kind": "invalid", "reason": error}
                elif length == 0:
                    event = {"kind": "zero-length"}
                else:
                    try:
                        report = next(read_reports(io.BytesIO(buf[:size]), self.direction_map))
                        event = {"kind": "report", **report}
                    except ValueError as exc:
                        event = {"kind": "invalid", "reason": str(exc)}
            events.append(dict(event, offset=self.offset, bytes=size))
            self.offset += size
            del buf[:size]
        return events


def show(event, ms):
    prefix = f"{ms / 1000:6.2f}s" if ms is not None else "time unknown"
    kind = event["kind"]
    if kind == "report":
        targets = [f"{t['range_m']} m {t['direction']} closing {t['closing_mps']:+.2f} m/s"
                   f" (raw 0x{t['direction_raw']:02X})"
                   for t in event["targets"]]
        message = ", ".join(targets) or "decoded report: 0 targets"
    elif kind == "invalid":
        message = f"invalid at byte {event['offset']}: {event['bytes']} byte(s), {event['reason']}"
    else:
        message = "zero-length packet (meaning unverified)"
    print(f"{prefix}  {message}", flush=True)


def capture_events(path, direction_map=None):
    decoder = StreamDecoder(direction_map or LOCAL_MAP)
    last_ms = None
    journal_path = Path(str(path) + ".jsonl")
    with path.open("rb") as raw:
        if journal_path.exists():
            last_ms = 0
            ended = False
            with journal_path.open() as journal:
                first = journal.readline()
                header = json.loads(first) if first else {}
                lines = journal
                if header.get("kind") == "direction-map":
                    recorded = header["name"]
                    if recorded not in APPROACH_BYTE or header["ms"] != 0:
                        raise ValueError("invalid direction mapping in journal")
                    decoder = StreamDecoder(direction_map or recorded)
                elif first:
                    lines = chain((first,), journal)
                yield 0, dict(kind="direction-map", name=decoder.direction_map)
                for line in lines:
                    event = json.loads(line)
                    ms = event["ms"]
                    if ended or type(ms) is not int or ms < last_ms:
                        raise ValueError("invalid event order or timestamp")
                    last_ms = ms
                    if event["kind"] == "read":
                        size = event["bytes"]
                        if type(size) is not int or not 1 <= size <= 4096 or event["offset"] != raw.tell():
                            raise ValueError("invalid read span")
                        data = raw.read(size)
                        if len(data) != size:
                            raise ValueError("raw file shorter than journal")
                        for packet in decoder.feed(data):
                            yield ms, packet
                    elif event["kind"] == "prompt":
                        yield ms, event
                    elif event["kind"] == "end":
                        ended = True
                    else:
                        raise ValueError("unknown journal event")
            if not ended or raw.read(1):
                raise ValueError("incomplete capture or unmatched journal")
        else:
            yield 0, dict(kind="direction-map", name=decoder.direction_map)
            while chunk := raw.read(4096):
                for packet in decoder.feed(chunk):
                    yield None, packet
        for packet in decoder.feed(b"", final=True):
            yield last_ms, packet
    if decoder.offset == 0:
        raise ValueError("capture contains no bytes")
    yield last_ms, dict(kind="end")


def replay(path, direction_map=None):
    counts = Counter()
    for ms, event in capture_events(path, direction_map):
        kind = event["kind"]
        if kind == "direction-map":
            print(f"Direction mapping: {event['name']}")
        elif kind == "prompt":
            print(f"{ms / 1000:6.2f}s  {event['text']}")
        elif kind != "end":
            counts[kind] += event["bytes"] if kind == "invalid" else 1
            show(event, ms)
    print(f"{counts['report']} target reports, {counts['zero-length']} zero-length packets, "
          f"{counts['invalid']} invalid/unframed bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--direction-map", choices=APPROACH_BYTE,
                        help="override recorded mapping (older local captures default to local-bench)")
    args = parser.parse_args()
    try:
        replay(args.capture, args.direction_map)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Replay failed: {exc}\n")
