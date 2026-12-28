import struct
import unittest
from unittest.mock import patch
from simulator.ble_replay import ReceiverDisplay, ReplayReceiver


def fragment(index, offset, final, payload):
    return struct.pack("<HHB", index, offset, final) + payload


class ReplayBLETests(unittest.TestCase):
    def test_accept_only_complete_matching_event(self):
        row = {"ms": 100, "kind": "report", "targets": []}
        receiver = ReplayReceiver([row])
        self.assertIsNone(receiver.feed(fragment(0, 0, 0, b'{"ms":100,')))
        self.assertEqual(receiver.feed(fragment(0, 10, 1, b'"kind":"report","targets":[]}')), row)

    def test_reject_missing_fragment_wrong_event_and_malformed(self):
        for packet in (b'', fragment(0, 1, 1, b'{}'), fragment(1, 0, 1, b'{}'),
                       fragment(0, 0, 2, b'{}'), fragment(0, 0, 1, b'{}'),
                       fragment(0, 0, 1, b'x'), fragment(0, 0, 1, b'{"ms":false}')):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                ReplayReceiver([{"ms": 0}]).feed(packet)

    @patch("simulator.bench_view.time.monotonic")
    def test_gap_zero_length_disconnect_and_fresh_recovery(self, clock):
        view = ReceiverDisplay("bench", "local-bench")
        report = {"kind": "report", "targets": [{"range_m": 2}]}
        clock.return_value = 0
        view.update(report, 17870)
        clock.return_value = .500
        self.assertEqual(view.snapshot()["event"]["targets"], report["targets"])
        clock.return_value = .502
        self.assertEqual(view.snapshot()["event"], {"kind": "invalid", "reason": "stale report"})
        view.fault("zero-length")
        self.assertEqual(view.snapshot()["event"]["reason"], "zero-length")
        view.update(report, 19404)
        self.assertEqual(view.snapshot()["event"]["targets"], report["targets"])
        view.fault("Bluetooth disconnected")
        self.assertNotIn("targets", view.snapshot()["event"])
