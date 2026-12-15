"""Batch replay through the compiled C++ engine, no Python threat decisions."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from simulator.model import generate, encode, SCENARIOS

ROOT=Path(__file__).resolve().parents[1]

def run(scenario="single", range_m=150, seed=7, noise=True):
    samples=list(generate(scenario,range_m,seed,noise=noise))
    binary=Path(os.environ.get("VELORADAR_ENGINE", str(ROOT/"build"/"engine_cli")))
    proc=subprocess.run([str(binary)], input="\n".join(map(encode,samples))+"\n",
                        capture_output=True,text=True,check=True,timeout=10)
    results=[json.loads(line) for line in proc.stdout.splitlines()]
    if len(results)!=len(samples):
        raise RuntimeError("Engine output count mismatch")
    for sample,result in zip(samples,results):
        sample["assessment"]=result
    return dict(scenario=scenario,range_m=range_m,seed=seed,noise=noise,samples=samples)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--scenario",choices=SCENARIOS,default="single")
    parser.add_argument("--range",dest="range_m",type=int,choices=[25,50,100,150],default=150)
    parser.add_argument("--seed",type=int,default=7)
    parser.add_argument("--no-noise",action="store_true")
    args=parser.parse_args()
    print(json.dumps(run(args.scenario,args.range_m,args.seed,not args.no_noise),allow_nan=False))
