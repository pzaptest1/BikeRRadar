"""Receive the ESP32-S3 recorded walk over BLE on a Mac."""
import argparse
import asyncio
import json
from pathlib import Path
import struct
from threading import Thread
import time

from .bench_view import LiveView, dashboard
from .firmware_replay import replay_rows

SERVICE = "3e85f100-8cb7-4da2-8df8-c309ac801157"
STREAM = "3e85f101-8cb7-4da2-8df8-c309ac801157"


class ReplayReceiver:
    def __init__(self, expected):
        self.expected = expected
        self.index = 0
        self.buffer = bytearray()

    def feed(self, packet):
        if len(packet) <= 5 or self.index >= len(self.expected):
            raise ValueError("unexpected BLE fragment")
        index, offset, final = struct.unpack_from("<HHB", packet)
        if (index != self.index or offset != len(self.buffer) or final > 1
                or offset + len(packet) - 5 > 65535):
            raise ValueError("invalid BLE sequence or offset")
        self.buffer.extend(packet[5:])
        if not final:
            return None
        # This bench knows the capture. Check the entire event before displaying it.
        event = json.loads(self.buffer)
        if json.dumps(event, sort_keys=True) != json.dumps(self.expected[index], sort_keys=True):
            raise ValueError(f"BLE event {index} differs from the recording")
        self.index += 1
        self.buffer.clear()
        return event


class ReceiverDisplay(LiveView):
    def snapshot(self):
        data = super().snapshot()
        data["transport"] = "BLE REPLAY"
        event = data["event"] or {}
        if event.get("kind") == "report" and data["age"] > 500:
            data["event"] = dict(kind="invalid", reason="stale report")
        return data

    def fault(self, reason):
        self.update(dict(kind="invalid", reason=reason), None)


async def session(device, expected, view, mode):
    from bleak import BleakClient

    receiver = ReplayReceiver(expected)
    disconnected = asyncio.Event()
    error = None
    first_report = None
    last_report = None
    stale_seen = False
    gap_pass = False
    requested = None
    stale_at = None

    def link_lost(_):
        nonlocal stale_at
        view.fault("Bluetooth disconnected")
        stale_at = time.monotonic()
        print("Radar unavailable · Bluetooth disconnected", flush=True)
        disconnected.set()

    def receive(_, packet):
        nonlocal error, first_report, last_report, stale_seen, gap_pass
        if error or disconnected.is_set():
            return
        try:
            event = receiver.feed(packet)
            if event is None:
                return
            now = time.monotonic()
            kind = event["kind"]
            if kind == "report":
                if first_report is None:
                    first_report = now
                if stale_seen and last_report and last_report[0] == 17870 and event["ms"] == 19404:
                    gap_pass = True
                last_report = (event["ms"], now)
                stale_seen = False
                readings = [f"{t['range_m']} m {t['direction']}" for t in event["targets"]]
                print(f"{event['ms']:5d} ms · {', '.join(readings) or 'zero targets'}", flush=True)
                view.update(event, event["ms"])
            else:
                reason = event.get("reason", kind)
                view.fault(reason)
                print(f"Radar unavailable · {reason}", flush=True)
        except (ValueError, RecursionError) as exc:
            error = exc
            view.fault("invalid BLE replay")

    view.fault("connecting")
    async with BleakClient(device, disconnected_callback=link_lost, timeout=15) as client:
        await client.start_notify(STREAM, receive)
        start = time.monotonic()
        deadline = start + expected[-1]["ms"] / 1000 + 8
        while time.monotonic() < deadline:
            if error:
                raise error
            if disconnected.is_set():
                raise ConnectionError("Bluetooth disconnected mid-replay")
            snap = view.snapshot()
            if last_report and not stale_seen and (snap["event"] or {}).get("reason") == "stale report":
                stale_seen = True
                print(f"Radar unavailable · stale after {snap['age']} ms "
                      f"(recorded report {last_report[0]} ms)", flush=True)
            if mode == "disconnect" and first_report and time.monotonic() - first_report > .35:
                requested = time.monotonic()
                await client.disconnect()
                await asyncio.wait_for(disconnected.wait(), 5)
                if view.snapshot()["event"].get("reason") != "Bluetooth disconnected":
                    raise RuntimeError("disconnect failed to clear displayed targets")
                print(f"Disconnect request to unavailable: {(stale_at-requested)*1000:.1f} ms", flush=True)
                return
            if mode == "recover" and first_report and time.monotonic() - first_report > .35:
                print(f"Fresh report after resubscription: {(first_report-start)*1000:.1f} ms", flush=True)
                return
            if receiver.index == len(expected):
                print(f"Matched all {receiver.index} events.", flush=True)
                if mode == "verify" and not gap_pass:
                    raise RuntimeError("expected 17.870–19.404 s stale/recovery transition missing")
                return
            await asyncio.sleep(.01)
        raise TimeoutError("timed out waiting for BLE replay")


async def run(args, expected, view):
    from bleak import BleakScanner

    device = await BleakScanner.find_device_by_filter(
        lambda _, adv: SERVICE in adv.service_uuids, service_uuids=[SERVICE], timeout=15)
    if device is None:
        raise RuntimeError("VeloRadar BLE replay service not found")
    if args.verify:
        for mode in ("verify", "disconnect", "recover"):
            await session(device, expected, view, mode)
            await asyncio.sleep(.5)
    else:
        while True:
            try:
                await session(device, expected, view, "display")
            except ConnectionError as exc:
                print(exc, flush=True)
            await asyncio.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--port", type=int, default=8083)
    parser.add_argument("--verify", action="store_true", help="exercise the 24 December both-direction walk and reconnect")
    args = parser.parse_args()
    expected = [dict(ms=ms, **row) for ms, row in replay_rows(args.capture)]
    view = ReceiverDisplay(args.capture.name, expected[0]["name"])
    with dashboard(args.port, view.snapshot) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            asyncio.run(run(args, expected, view))
        except KeyboardInterrupt:
            pass
        except Exception as exc:
            parser.exit(1, f"BLE receiver: {exc}\n")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
