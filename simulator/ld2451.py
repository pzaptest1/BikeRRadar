"""Read aligned LD2451 target reports from a binary capture (protocol v1.03, §1.3)."""
import argparse
import io
import json

HEADER = bytes.fromhex("f4 f3 f2 f1")
TAIL = bytes.fromhex("f8 f7 f6 f5")
APPROACH_BYTE = {"published": 0, "local-bench": 1}
EXAMPLE = bytes.fromhex(
    "f4 f3 f2 f1 11 00 03 01 "
    "8a 28 00 3c 15 8a 1e 01 3c 0f 76 5f 00 3c 0f f8 f7 f6 f5"
)


def read_exact(stream, size):
    data = bytearray()
    while len(data) < size:
        chunk = stream.read(size - len(data))
        if not chunk:
            raise ValueError("truncated report")
        data.extend(chunk)
    return data


def read_reports(stream, direction_map="published"):
    """Yield complete reports, stopping at the first missing or invalid record."""
    approach_byte = APPROACH_BYTE[direction_map]
    offset = 0
    while True:
        first = stream.read(1)
        if not first:
            if offset == 0:
                raise ValueError("empty input: no radar report")
            return
        try:
            if first + read_exact(stream, 3) != HEADER:
                raise ValueError("invalid report header")
            length = int.from_bytes(read_exact(stream, 2), "little")
            count, alarm = read_exact(stream, 2)
            if length != 2 + 5 * count:
                raise ValueError("payload length disagrees with target count")
            if alarm not in (0, 1):
                raise ValueError("invalid approach alarm")
            targets = []
            for index in range(count):
                angle, distance, direction, speed, snr = read_exact(stream, 5)
                if distance > 100 or speed > 120 or direction not in (0, 1):
                    raise ValueError(f"invalid measurement in target {index + 1}")
                approaching = direction == approach_byte
                targets.append({
                    "angle_deg": angle - 128,
                    "range_m": distance,
                    "direction_raw": direction,
                    "direction": "approaching" if approaching else "receding",
                    "closing_mps": (speed if approaching else -speed) / 3.6,
                    "snr": snr,
                })
            if read_exact(stream, 4) != TAIL:
                raise ValueError("invalid report tail")
        except ValueError as exc:
            raise ValueError(f"report at byte {offset}: {exc}") from exc
        yield {"approach_alarm": bool(alarm), "targets": targets}
        offset += 10 + length


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", action="store_true", help="decode Hi-Link's published packet")
    source.add_argument("--file", metavar="PATH", help="decode a raw binary report file")
    args = parser.parse_args()
    try:
        with (io.BytesIO(EXAMPLE) if args.example else open(args.file, "rb")) as stream:
            for report in read_reports(stream):
                print(json.dumps(report))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"LD2451 reader: {exc}\n")


if __name__ == "__main__":
    main()
