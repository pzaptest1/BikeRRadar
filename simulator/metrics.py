"""Synthetic replay metrics; these are not real-world performance claims."""
import math
from bisect import bisect_right

_WARNING_STATES = {"DETECTED", "APPROACHING", "HIGH", "IMMINENT"}


def percentiles(values):
    ordered=sorted(values)
    result={}
    for percentile in (50,90,95):
        if not ordered:
            result[f"p{percentile}"]=None
        else:
            index=math.ceil(percentile*len(ordered)/100)-1
            result[f"p{percentile}"]=ordered[index]
    return result


def summarize(samples, range_m):
    truth_times=[sample["now_ms"] for sample in samples]
    truth_frames=[sample["truth"] for sample in samples]

    def truth_at(captured_ms):
        index=bisect_right(truth_times,captured_ms)-1
        return truth_frames[index] if index>=0 else []

    truth_first={}
    warning_first={}
    truth_target_samples=0
    missed_target_samples=0
    false_detection_samples=0
    false_warning_samples=0
    warning_estimates=[]
    counted_capture_times=set()
    for sample in samples:
        frame=sample["frame"]
        observed_truth=truth_at(frame["captured_ms"]) if frame else []
        observed_truth_ids={target["id"] for target in observed_truth}
        truth_ids={target["id"] for target in observed_truth if target["range_m"]<=range_m}
        measured_ids={target["id"] for target in (frame or {}).get("targets",[])}
        if frame and frame["captured_ms"] not in counted_capture_times:
            counted_capture_times.add(frame["captured_ms"])
            truth_target_samples+=len(truth_ids)
            missed_target_samples+=len(truth_ids-measured_ids)
            false_detection_samples+=len(measured_ids-observed_truth_ids)
        for target in sample["truth"]:
            if target["range_m"]<=range_m:
                target_id=target["id"]
                truth_first.setdefault(target_id,sample["now_ms"])
        assessment=sample["assessment"]
        if assessment["state"] in _WARNING_STATES:
            if assessment["time_s"]>=0:
                warning_estimates.append(assessment["time_s"])
            target_id=assessment["target_id"]
            if target_id not in observed_truth_ids:
                false_warning_samples+=1
            elif target_id in truth_first:
                warning_first.setdefault(target_id,sample["now_ms"])
    warning_delays=[warning_first[target_id]-first for target_id,first in truth_first.items()
                    if target_id in warning_first]
    return {
        "truth_target_samples":truth_target_samples,
        "missed_target_samples":missed_target_samples,
        "false_detection_samples":false_detection_samples,
        "false_warning_samples":false_warning_samples,
        "warning_delay_ms":percentiles(warning_delays),
        "range_over_closing_estimate_s":percentiles(warning_estimates),
    }