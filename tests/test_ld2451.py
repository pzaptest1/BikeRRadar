import io
import unittest

from simulator.ld2451 import EXAMPLE, read_reports


class ShortReads(io.BytesIO):
    def read(self, size):
        return super().read(min(1, size))


class LD2451Tests(unittest.TestCase):
    def test_published_example_split_and_concatenated(self):
        empty = bytes.fromhex("f4f3f2f1 0200 0000 f8f7f6f5")
        report, quiet = read_reports(ShortReads(EXAMPLE + empty))
        self.assertEqual(quiet, {"approach_alarm": False, "targets": []})
        self.assertTrue(report["approach_alarm"])
        targets = report["targets"]
        self.assertEqual([t["range_m"] for t in targets], [40, 30, 95])
        self.assertEqual([t["angle_deg"] for t in targets], [10, 10, -10])
        self.assertEqual([t["snr"] for t in targets], [21, 15, 15])
        for target, speed in zip(targets, [60, -60, 60]):
            self.assertAlmostEqual(target["closing_mps"], speed / 3.6)

    def test_every_truncation_and_trailing_junk(self):
        for size in range(len(EXAMPLE)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                list(read_reports(io.BytesIO(EXAMPLE[:size])))
        reports = read_reports(io.BytesIO(EXAMPLE + b'x'))
        next(reports)
        with self.assertRaises(ValueError):
            next(reports)

    def test_invalid_fields_reject_entire_report(self):
        for offset, byte in [(0, 0), (4, 16), (5, 255), (6, 4), (7, 2),
                             (9, 101), (10, 2), (11, 121), (-1, 0)]:
            packet = bytearray(EXAMPLE)
            packet[offset] = byte
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                list(read_reports(io.BytesIO(packet)))

    def test_wire_limits(self):
        packet = bytes.fromhex("f4f3f2f1 0c00 0200 0000010000 ff640178ff f8f7f6f5")
        report, = read_reports(io.BytesIO(packet))
        self.assertEqual([t["range_m"] for t in report["targets"]], [0, 100])
        self.assertAlmostEqual(report["targets"][1]["closing_mps"], -120 / 3.6)
