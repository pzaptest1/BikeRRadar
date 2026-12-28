import json
import tempfile
import unittest
from pathlib import Path

from simulator.bench_view import load_capture
from simulator.ld2451 import EXAMPLE, HEADER, TAIL


class BenchViewTests(unittest.TestCase):
    def test_recorded_and_untimed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "walk.bin"
            path.write_bytes(EXAMPLE + HEADER + b"\0\0" + TAIL + b"x")
            raw = load_capture(path)
            self.assertTrue(all(e["ms"] is None for e in raw["events"]))
            self.assertEqual([e["kind"] for e in raw["events"]], ["report", "zero-length", "invalid"])
            rows = [dict(kind="direction-map", ms=0, name="published"),
                    dict(kind="read", ms=100, offset=0, bytes=8),
                    dict(kind="read", ms=800, offset=8, bytes=path.stat().st_size - 8),
                    dict(kind="end", ms=2000)]
            journal = Path(str(path) + ".jsonl")
            journal.write_text("".join(json.dumps(row) + "\n" for row in rows))
            replay = load_capture(path)
            self.assertEqual(replay["duration"], 2000)
            self.assertEqual(replay["events"][0]["ms"], 800)
            self.assertEqual(replay["events"][0]["targets"][0]["direction"], "approaching")
            journal.write_text(journal.read_text().replace('"ms": 800', '"ms": 10'))
            with self.assertRaises(ValueError):
                load_capture(path)
