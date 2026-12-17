"""Record raw LD2451 serial bytes on macOS or Linux."""
import argparse
import os
from pathlib import Path
import select
import sys
import tempfile
import termios
import time
import tty


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="USB serial device path")
    parser.add_argument("--seconds", type=int, default=60, help="capture duration (default 60)")
    parser.add_argument("--output", type=Path, help="new output file (default: a temporary file)")
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("--seconds must be positive")

    with open(args.port, "rb", buffering=0) as radar:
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
                print(f"Recording {args.seconds} seconds to {capture.name}", flush=True)
                deadline = time.monotonic() + args.seconds
                while (remaining := deadline - time.monotonic()) > 0:
                    if not select.select([radar], [], [], remaining)[0]:
                        break
                    data = os.read(radar.fileno(), 4096)
                    if not data:
                        raise OSError("serial port closed early")
                    capture.write(data)
                print(f"Saved {capture.tell()} bytes to {capture.name}")
        finally:
            termios.tcsetattr(radar, termios.TCSANOW, previous)


if __name__ == "__main__":
    try:
        main()
    except (OSError, termios.error) as exc:
        sys.exit(f"Capture failed: {exc}")
