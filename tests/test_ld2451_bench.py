import unittest

from simulator.ld2451 import EXAMPLE, HEADER, TAIL
from simulator.ld2451_bench import StreamDecoder


class BenchTests(unittest.TestCase):
    def test_local_walk_direction_and_signed_speed(self):
        packet = bytes.fromhex("f4f3f2f1 0c00 0200 8002000301 8005010301 f8f7f6f5")
        targets = StreamDecoder().feed(packet)[0]["targets"]
        self.assertEqual([t["direction_raw"] for t in targets], [0, 1])
        self.assertEqual([t["direction"] for t in targets], ["receding", "approaching"])
        self.assertEqual([t["closing_mps"] for t in targets], [-3 / 3.6, 3 / 3.6])
        published = StreamDecoder("published").feed(packet)[0]["targets"]
        self.assertEqual([t["closing_mps"] for t in published], [3 / 3.6, -3 / 3.6])

    def test_chunk_boundaries_and_byte_accounting(self):
        empty = HEADER + b"\0\0" + TAIL
        data = b"noise" + empty + EXAMPLE + EXAMPLE[:9]
        decoder = StreamDecoder()
        events = []
        for byte in data:
            events.extend(decoder.feed(bytes([byte])))
        events.extend(decoder.feed(b"", final=True))
        self.assertEqual(sum(e["bytes"] for e in events), len(data))
        packets = [e for e in events if e["kind"] != "invalid"]
        self.assertEqual([e["kind"] for e in packets], ["zero-length", "report"])
        self.assertEqual(len(packets[1]["targets"]), 3)

    def test_corrupt_length_and_measurement_recover(self):
        corrupt = bytearray(EXAMPLE)
        corrupt[10] = 7
        data = HEADER + b"\xff\xff" + corrupt + EXAMPLE
        events = StreamDecoder().feed(data, final=True)
        self.assertEqual(sum(e["bytes"] for e in events), len(data))
        self.assertEqual([e["kind"] for e in events].count("report"), 1)
        self.assertTrue(any(e["kind"] == "invalid" for e in events))
