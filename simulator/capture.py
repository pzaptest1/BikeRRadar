"""Versioned synthetic capture format for deterministic engine replay."""
import json
import math
from pathlib import Path
from simulator.model import PROFILE_INTERVAL_MS, SCENARIOS, generate

SCHEMA = "veloradar.capture"
SCHEMA_VERSION = 1
_METADATA_KEYS = {
    "scenario", "range_m", "seed", "noise", "duration_s", "dt_ms",
    "miss_probability", "false_detection_probability", "latency_ms", "jitter_ms",
}
_SAMPLE_KEYS = {"now_ms", "bike_kmh", "truth", "frame", "dropout"}


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _integer(value, minimum=0):
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def validate_capture(capture):
    if not isinstance(capture, dict) or set(capture) != {"schema", "schema_version", "metadata", "samples"}:
        raise ValueError("Invalid capture envelope")
    if (capture["schema"] != SCHEMA or not _integer(capture["schema_version"],1)
            or capture["schema_version"] != SCHEMA_VERSION):
        raise ValueError("Unsupported capture schema")
    metadata = capture["metadata"]
    if not isinstance(metadata, dict) or set(metadata) not in (_METADATA_KEYS, _METADATA_KEYS | {"profile"}):
        raise ValueError("Invalid capture metadata")
    if metadata.get("profile", "generic") not in tuple(PROFILE_INTERVAL_MS):
        raise ValueError("Unknown measurement profile")
    if (not isinstance(metadata["scenario"],str)
            or (metadata["scenario"] not in SCENARIOS and metadata["scenario"] != "golden")):
        raise ValueError("Invalid capture scenario")
    if metadata["range_m"] not in (25, 50, 100, 150):
        raise ValueError("Invalid capture range")
    if not _integer(metadata["seed"]) or metadata["seed"] > 2**31 - 1:
        raise ValueError("Invalid capture seed")
    if not isinstance(metadata["noise"], bool):
        raise ValueError("Invalid capture noise setting")
    if not _number(metadata["duration_s"]) or not 0 < metadata["duration_s"] <= 60:
        raise ValueError("Invalid capture duration")
    if not _integer(metadata["dt_ms"], 20) or metadata["dt_ms"] > 1000:
        raise ValueError("Invalid capture sample interval")
    for key in ("miss_probability", "false_detection_probability"):
        if not _number(metadata[key]) or not 0 <= metadata[key] <= 1:
            raise ValueError("Invalid capture fault probability")
    if (not _integer(metadata["latency_ms"]) or metadata["latency_ms"] > 60000
            or not _integer(metadata["jitter_ms"]) or metadata["jitter_ms"] > 60000):
        raise ValueError("Invalid capture timing")
    samples = capture["samples"]
    max_samples = int(metadata["duration_s"] * 1000 / metadata["dt_ms"]) + 1
    if not isinstance(samples, list) or not samples or len(samples) > max_samples:
        raise ValueError("Invalid capture sample count")
    previous_ms = -1
    for sample in samples:
        if not isinstance(sample, dict) or set(sample) != _SAMPLE_KEYS:
            raise ValueError("Invalid capture sample")
        if (not _integer(sample["now_ms"]) or sample["now_ms"] <= previous_ms
            or sample["now_ms"] > metadata["duration_s"] * 1000):
            raise ValueError("Capture time must be strictly increasing")
        previous_ms = sample["now_ms"]
        if not _number(sample["bike_kmh"]) or not isinstance(sample["dropout"], bool):
            raise ValueError("Invalid capture sample values")
        truth = sample["truth"]
        if not isinstance(truth, list):
            raise ValueError("Invalid capture truth")
        for target in truth:
            if (not isinstance(target, dict) or set(target) != {"id", "gap_m", "lateral_m", "range_m", "closing_mps"}
                    or not _integer(target["id"],1) or target["id"] > 2**32-1
                    or not all(_number(target[key]) for key in ("gap_m", "lateral_m", "range_m", "closing_mps"))):
                raise ValueError("Invalid truth target")
        frame = sample["frame"]
        if frame is None:
            continue
        if (not isinstance(frame, dict) or set(frame) != {"captured_ms", "healthy", "targets"}
                or not _integer(frame["captured_ms"]) or not isinstance(frame["healthy"], bool)
                or not isinstance(frame["targets"], list) or len(frame["targets"]) > 16):
            raise ValueError("Invalid captured frame")
        for target in frame["targets"]:
            if (not isinstance(target, dict) or set(target) != {"id", "range_m", "closing_mps"}
                    or not _integer(target["id"],1) or target["id"] > 2**32-1
                    or not all(_number(target[key]) for key in ("range_m", "closing_mps"))):
                raise ValueError("Invalid captured target")
    return capture


def create_capture(scenario="single", range_m=150, seed=7, noise=True, duration_s=20, dt_ms=None,
                   miss_probability=0, false_detection_probability=0, latency_ms=0, jitter_ms=0, profile="generic"):
    if profile not in PROFILE_INTERVAL_MS:
        raise ValueError("Unknown measurement profile")
    if dt_ms is None:
        dt_ms = PROFILE_INTERVAL_MS[profile]
    metadata = {
        "scenario": scenario, "range_m": range_m, "seed": seed, "noise": noise,
        "duration_s": duration_s, "dt_ms": dt_ms, "miss_probability": miss_probability,
        "false_detection_probability": false_detection_probability, "latency_ms": latency_ms,
        "jitter_ms": jitter_ms,
    }
    if profile != "generic":
        metadata["profile"] = profile
    capture = {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "metadata": metadata,
               "samples": list(generate(scenario, range_m, seed, duration_s, dt_ms, noise,
                                        miss_probability, false_detection_probability, latency_ms, jitter_ms, profile))}
    return validate_capture(capture)


def load_capture(path):
    try:
        with Path(path).open(encoding="utf-8") as source:
            return validate_capture(json.load(source))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Unable to read capture") from exc


def save_capture(path, capture):
    validate_capture(capture)
    with Path(path).open("w", encoding="utf-8") as destination:
        json.dump(capture, destination, indent=2, allow_nan=False)
        destination.write("\n")