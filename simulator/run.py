"""Batch replay through the compiled C++ engine, no Python threat decisions."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from simulator.capture import create_capture, validate_capture
from simulator.metrics import summarize
from simulator.model import encode, SCENARIOS

ROOT=Path(__file__).resolve().parents[1]

def replay_capture(capture, binary=None):
    validate_capture(capture)
    samples=capture["samples"]
    engine=Path(binary or os.environ.get("VELORADAR_ENGINE", str(ROOT/"build"/"engine_cli")))
    proc=subprocess.run([str(engine)], input="\n".join(map(encode,samples))+"\n",
                        capture_output=True,text=True,check=True,timeout=10)
    results=[json.loads(line) for line in proc.stdout.splitlines()]
    if len(results)!=len(samples):
        raise RuntimeError("Engine output count mismatch")
    replayed=[dict(sample,assessment=result) for sample,result in zip(samples,results)]
    metadata=capture["metadata"]
    return dict(schema="veloradar.replay",schema_version=1,**metadata,samples=replayed,
                metrics=summarize(replayed,metadata["range_m"]))


def run(scenario="single", range_m=150, seed=7, noise=True, **options):
    return replay_capture(create_capture(scenario,range_m,seed,noise,**options))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    source=parser.add_mutually_exclusive_group()
    source.add_argument("--replay",metavar="CAPTURE",help="Replay a versioned capture JSON file")
    source.add_argument("--capture-out",metavar="CAPTURE",help="Write generated input frames to a versioned capture file")
    parser.add_argument("--scenario",choices=SCENARIOS,default="single")
    parser.add_argument("--range",dest="range_m",type=int,choices=[25,50,100,150],default=150)
    parser.add_argument("--seed",type=int,default=7)
    parser.add_argument("--no-noise",action="store_true")
    parser.add_argument("--duration",type=float,default=20,help="Synthetic duration in seconds (max 60)")
    parser.add_argument("--dt-ms",type=int,default=100,help="Frame cadence in milliseconds")
    parser.add_argument("--miss-probability",type=float,default=0)
    parser.add_argument("--false-detection-probability",type=float,default=0)
    parser.add_argument("--latency-ms",type=int,default=0)
    parser.add_argument("--jitter-ms",type=int,default=0)
    args=parser.parse_args()
    if args.replay:
        from simulator.capture import load_capture
        result=replay_capture(load_capture(args.replay))
    else:
        capture=create_capture(args.scenario,args.range_m,args.seed,not args.no_noise,args.duration,args.dt_ms,
                       args.miss_probability,args.false_detection_probability,args.latency_ms,args.jitter_ms)
        if args.capture_out:
            from simulator.capture import save_capture
            save_capture(args.capture_out,capture)
        result=replay_capture(capture)
    print(json.dumps(result,allow_nan=False))
