import json
import tempfile
import unittest
from pathlib import Path

from simulator.firmware_replay import replay_rows


class FirmwareReplayTests(unittest.TestCase):
    def test_preserves_timing_and_unknown_packets(self):
        with tempfile.TemporaryDirectory() as directory:
            capture = Path(directory) / "walk.bin"
            capture.write_bytes(bytes.fromhex("ff f4 f3 f2 f1 00 00 f8 f7 f6 f5"))
            with self.assertRaisesRegex(ValueError, "timing journal"):
                list(replay_rows(capture))
            journal = [{"ms": 12, "kind": "read", "offset": 0, "bytes": 11},
                       {"ms": 80, "kind": "end"}]
            Path(str(capture) + ".jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in journal))
            rows = list(replay_rows(capture))
            self.assertEqual([(ms, event["kind"]) for ms, event in rows],
                             [(0, "direction-map"), (12, "invalid"),
                              (12, "zero-length"), (80, "end")])
