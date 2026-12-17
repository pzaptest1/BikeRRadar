import os
from pathlib import Path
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
                       os.ttyname(slave), "--seconds", "1", "--output", str(path)]
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True) as recorder:
                ready = recorder.stdout.readline()
                if ready.startswith("Recording"):
                    os.write(master, bytes(range(256)))
                stdout, stderr = recorder.communicate(timeout=5)
                self.assertEqual(recorder.returncode, 0, stderr)
                self.assertIn("256 bytes", stdout)
            self.assertEqual(path.read_bytes(), bytes(range(256)))
            again = subprocess.run(command, capture_output=True, timeout=5)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual(path.read_bytes(), bytes(range(256)))
