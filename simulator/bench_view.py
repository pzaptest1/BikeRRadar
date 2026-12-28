"""Display recorded LD2451 measurements in a loopback browser dashboard."""
import argparse
import json
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Lock
import time

from .ld2451 import APPROACH_BYTE
from .ld2451_bench import capture_events
from .server import Handler, WEB


def load_capture(path, direction_map=None):
    result = dict(mode="replay", source=path.name, events=[])
    for ms, event in capture_events(path, direction_map):
        kind = event["kind"]
        if kind == "direction-map":
            result["mapping"] = event["name"]
        elif kind == "end":
            result["duration"] = ms
        elif kind != "prompt":
            result["events"].append(dict(event, ms=ms))
    return result


class LiveView:
    def __init__(self, source, mapping):
        self.lock = Lock()
        self.source = source
        self.mapping = mapping
        self.event = None
        self.received = None

    def update(self, event, ms):
        with self.lock:
            self.event = dict(event, ms=ms)
            self.received = time.monotonic()

    def snapshot(self):
        with self.lock:
            age = None if self.received is None else int((time.monotonic() - self.received) * 1000)
            return dict(mode="live", source=self.source, mapping=self.mapping, event=self.event, age=age)


def dashboard(port, snapshot):
    class BenchHandler(Handler):
        def do_GET(self):
            if self.path == "/api/bench":
                self.send(200, json.dumps(snapshot()).encode(), "application/json")
            elif self.path == "/":
                self.send(200, (WEB / "bench.html").read_bytes(), "text/html")
            elif self.path == "/bench.js":
                self.send(200, (WEB / "bench.js").read_bytes(), "text/javascript")
            elif self.path == "/style.css":
                super().do_GET()
            else:
                self.send(404, b"Not found", "text/plain")

        def log_request(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), BenchHandler)
    print(f"Bench dashboard: http://127.0.0.1:{server.server_port}", flush=True)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--direction-map", choices=APPROACH_BYTE)
    parser.add_argument("--port", type=int, default=8081)
    args = parser.parse_args()
    try:
        result = load_capture(args.capture, args.direction_map)
        with dashboard(args.port, lambda: result) as server:
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Bench dashboard: {exc}\n")


if __name__ == "__main__":
    main()
