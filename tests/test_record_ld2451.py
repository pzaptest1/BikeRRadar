import json
import os
from pathlib import Path

from simulator.ld2451 import EXAMPLE
import pty
import subprocess
import sys
import tempfile
import unittest


class RecorderTests(unittest.TestCase):
    def test_preserves_bytes_from_a_serial_port(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.bin"
            command = [sys.executable, "-m", "simulator.record_ld2451",
                       os.ttyname(slave), "--live", "--direction-map", "published", "--seconds", "1", "--output", str(path)]
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True) as recorder:
                ready = recorder.stdout.readline()
                if ready.startswith("Recording"):
                    os.write(master, bytes(range(256)) + EXAMPLE)
                stdout, stderr = recorder.communicate(timeout=5)
                self.assertEqual(recorder.returncode, 0, stderr)
                self.assertIn(f"{256 + len(EXAMPLE)} bytes", stdout)
            self.assertEqual(path.read_bytes(), bytes(range(256)) + EXAMPLE)
            self.assertIn("40 m approaching closing +16.67 m/s (raw 0x00)", stdout)
            journal = Path(str(path) + ".jsonl")
            events = [json.loads(line) for line in journal.read_text().splitlines()]
            self.assertEqual(events[-1]["kind"], "end")
            self.assertEqual(sum(e["bytes"] for e in events if e["kind"] == "read"), 256 + len(EXAMPLE))
            times = [e["ms"] for e in events]
            self.assertEqual(times, sorted(times))
            replay = [sys.executable, "-m", "simulator.ld2451_bench", str(path)]
            result = subprocess.run(replay, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("256 invalid/unframed bytes", result.stdout)
            self.assertIn("40 m approaching closing +16.67 m/s (raw 0x00)", result.stdout)
            override = subprocess.run(replay + ["--direction-map", "local-bench"],
                                      capture_output=True, text=True, check=True, timeout=5)
            self.assertIn("40 m receding closing -16.67 m/s (raw 0x00)", override.stdout)
            journal.write_text(journal.read_text().splitlines()[0] + "\n")
            result = subprocess.run(replay, capture_output=True, text=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            again = subprocess.run(command, capture_output=True, timeout=5)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual(path.read_bytes(), bytes(range(256)) + EXAMPLE)
