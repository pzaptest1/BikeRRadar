"""Measure host CLI replay throughput for a deterministic synthetic capture."""
import argparse
import json
import platform
import subprocess
import time
from simulator.capture import create_capture
from simulator.metrics import percentiles
from simulator.model import encode, SCENARIOS
from simulator.run import ROOT


def benchmark(scenario="multiple", range_m=150, repeats=25):
    capture=create_capture(scenario,range_m,seed=7,noise=False)
    samples=capture["samples"]
    payload="\n".join(map(encode,samples))+"\n"
    binary=ROOT/"build"/"engine_cli"
    elapsed_ms=[]
    for _ in range(repeats):
        started=time.perf_counter_ns()
        proc=subprocess.run([str(binary)],input=payload,capture_output=True,text=True,check=True,timeout=10)
        results=proc.stdout.splitlines()
        if len(results)!=len(samples):
            raise RuntimeError("Engine output count mismatch")
        elapsed_ms.append((time.perf_counter_ns()-started)/1_000_000)
    return {
        "measurement":"host CLI process wall time; includes launch, text parsing and JSON output",
        "not_a_real_time_or_hardware_claim":True,
        "platform":platform.platform(),
        "python":platform.python_version(),
        "scenario":scenario,
        "range_m":range_m,
        "seed":7,
        "frames_per_replay":len(samples),
        "repeats":repeats,
        "replay_wall_ms":percentiles(elapsed_ms),
        "wall_us_per_frame":percentiles([value*1000/len(samples) for value in elapsed_ms]),
    }


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--scenario",choices=SCENARIOS,default="multiple")
    parser.add_argument("--range",dest="range_m",choices=(25,50,100,150),type=int,default=150)
    parser.add_argument("--repeats",type=int,default=25)
    args=parser.parse_args()
    if not 3<=args.repeats<=1000:
        parser.error("--repeats must be between 3 and 1000")
    print(json.dumps(benchmark(args.scenario,args.range_m,args.repeats),indent=2,allow_nan=False))