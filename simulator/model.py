"""Constant-velocity ground truth and a deliberately simple radar observation model."""
from dataclasses import dataclass
import math
import random

@dataclass(frozen=True)
class Vehicle:
    id: int
    initial_gap_m: float
    speed_kmh: float
    lateral_m: float = 2.0

SCENARIOS = {
    "single": ("Single overtake", 30, [Vehicle(1, 170, 90)]),
    "multiple": ("Multiple vehicles", 30, [Vehicle(1, 100, 65), Vehicle(2, 175, 100), Vehicle(3, 240, 85)]),
    "matching": ("Matching speed / receding", 30, [Vehicle(1, 45, 30), Vehicle(2, 65, 20)]),
    "empty": ("No targets", 30, []),
    "dropout": ("Radar frame dropout", 30, [Vehicle(1, 180, 80)]),
    "unhealthy": ("Radar self-reported fault", 30, [Vehicle(1, 150, 75)]),
}

def generate(scenario="single", range_m=150, seed=7, duration_s=20, dt_ms=100, noise=True,
             miss_probability=0, false_detection_probability=0, latency_ms=0, jitter_ms=0):
    if scenario not in SCENARIOS or range_m not in (25, 50, 100, 150):
        raise ValueError("Unsupported scenario or range")
    if not (0 < duration_s <= 60 and 20 <= dt_ms <= 1000):
        raise ValueError("Invalid simulation clock")
    if not isinstance(noise,bool):
        raise ValueError("Invalid noise setting")
    if any(not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or not 0<=value<=1
           for value in (miss_probability,false_detection_probability)):
        raise ValueError("Invalid detection probability")
    if (not isinstance(latency_ms,int) or isinstance(latency_ms,bool) or not 0<=latency_ms<=60000
            or not isinstance(jitter_ms,int) or isinstance(jitter_ms,bool) or not 0<=jitter_ms<=60000):
        raise ValueError("Invalid frame timing")
    _, bike_kmh, vehicles = SCENARIOS[scenario]
    rng = random.Random(seed)
    last = None
    pending = []
    for ms in range(0, int(duration_s*1000)+1, dt_ms):
        truth, observed = [], []
        for v in vehicles:
            speed=(v.speed_kmh-bike_kmh)/3.6
            gap=v.initial_gap_m-speed*ms/1000
            if gap <= 0:
                continue  # idealized rear-only field of view
            slant=math.hypot(gap,v.lateral_m)
            radial=speed*gap/slant
            truth.append(dict(id=v.id,gap_m=gap,lateral_m=v.lateral_m,range_m=slant,closing_mps=radial))
            if slant <= range_m and (not miss_probability or rng.random() >= miss_probability):
                measured=max(0.01,slant+(rng.gauss(0,0.25) if noise else 0))
                closing=radial+(rng.gauss(0,0.10) if noise else 0)
                observed.append(dict(id=v.id,range_m=measured,closing_mps=closing))
        dropout=scenario=="dropout" and (4000<=ms<8000 or ms<500)
        if not dropout:
            if false_detection_probability and rng.random() < false_detection_probability and len(observed)<16:
                observed.append(dict(id=2_000_000+ms//dt_ms,
                                     range_m=rng.uniform(0.1,range_m),closing_mps=rng.uniform(1,20)))
            frame=dict(captured_ms=ms,healthy=not(scenario=="unhealthy" and 4000<=ms<8000),targets=observed)
            jitter=rng.randint(-jitter_ms,jitter_ms) if jitter_ms else 0
            pending.append((ms+max(0,latency_ms+jitter),ms,frame))
        for _,_,frame in sorted((item for item in pending if item[0]<=ms),key=lambda item:(item[0],item[1])):
            last=frame
        pending=[item for item in pending if item[0]>ms]
        yield dict(now_ms=ms, bike_kmh=bike_kmh, truth=truth, frame=last, dropout=dropout)

def encode(sample):
    now=sample["now_ms"]
    frame=sample["frame"]
    if frame is None:
        return f"{now} NONE"
    targets=frame["targets"]
    output=[str(now), str(frame["captured_ms"]), str(int(frame["healthy"])), str(len(targets))]
    for t in targets:
        output.extend((str(t["id"]),format(t["range_m"],".9g"),format(t["closing_mps"],".9g")))
    return " ".join(output)
