import json
import random
import string
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from simulator.capture import load_capture, save_capture, validate_capture
from simulator.metrics import percentiles
from simulator.model import generate, encode, SCENARIOS
from simulator.run import replay_capture, run

class Tests(unittest.TestCase):
    def test_versioned_golden_capture_replay(self):
        capture=load_capture(Path(__file__).parent/"fixtures"/"golden_capture.json")
        self.assertEqual(capture["schema_version"],1)
        self.assertNotIn("assessment",capture["samples"][0])
        result=replay_capture(capture)
        self.assertEqual([(s["assessment"]["state"],s["assessment"]["reason"]) for s in result["samples"]],[
            ("FAULT","no_frame"),("APPROACHING","none"),("FAULT","stale"),
            ("FAULT","unhealthy"),("NO_DETECTION","none")])
        self.assertEqual(result["samples"][1]["assessment"]["target_id"],7)
        self.assertEqual(result["metrics"]["range_over_closing_estimate_s"]["p50"],8.0)
        self.assertEqual(replay_capture(capture),result)

    def test_capture_rejects_unsupported_version(self):
        capture=load_capture(Path(__file__).parent/"fixtures"/"golden_capture.json")
        capture["schema_version"]=999
        with self.assertRaises(ValueError):
            validate_capture(capture)

    def test_capture_rejects_unhashable_scenario(self):
        capture=load_capture(Path(__file__).parent/"fixtures"/"golden_capture.json")
        capture["metadata"]["scenario"]=["unexpected"]
        with self.assertRaises(ValueError):
            validate_capture(capture)

    def test_capture_cli_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            capture_path=Path(directory)/"capture.json"
            captured=subprocess.run([sys.executable,"-m","simulator.run","--scenario","empty",
                                     "--duration","1","--dt-ms","100","--capture-out",str(capture_path)],
                                    capture_output=True,text=True,check=True,timeout=10)
            capture=load_capture(capture_path)
            save_capture(capture_path,capture)
            replayed=subprocess.run([sys.executable,"-m","simulator.run","--replay",str(capture_path)],
                                    capture_output=True,text=True,check=True,timeout=10)
        self.assertEqual(json.loads(captured.stdout),json.loads(replayed.stdout))

    def test_injected_misses_false_returns_and_timing_are_deterministic(self):
        options=dict(scenario="single",range_m=150,seed=21,noise=False,
                     miss_probability=1,false_detection_probability=1,latency_ms=700,jitter_ms=0)
        first=list(generate(**options))
        self.assertEqual(first,list(generate(**options)))
        exposed=[s for s in first if s["frame"] and s["truth"]]
        self.assertTrue(exposed)
        for sample in exposed:
            truth_ids={target["id"] for target in sample["truth"]}
            measured_ids={target["id"] for target in sample["frame"]["targets"]}
            self.assertTrue(truth_ids.isdisjoint(measured_ids))
        self.assertTrue(any(s["frame"] and s["now_ms"]-s["frame"]["captured_ms"]>500 for s in first))

    def test_warning_delay_tracks_capture_delivery_latency(self):
        result=run("single",150,noise=False,duration_s=8,dt_ms=100,latency_ms=300)
        self.assertEqual(result["metrics"]["warning_delay_ms"]["p50"],300)

    def test_detection_counts_are_per_unique_capture(self):
        result=run("empty",noise=False,duration_s=1,dt_ms=100,
                   false_detection_probability=1,latency_ms=300)
        self.assertEqual(result["metrics"]["false_detection_samples"],8)

    def test_bad_fault_configuration(self):
        for options in ({"miss_probability":-0.1},{"false_detection_probability":1.1},
                        {"latency_ms":-1},{"jitter_ms":-1},{"jitter_ms":True}):
            with self.subTest(options=options),self.assertRaises(ValueError):
                list(generate(**options))

    def test_percentiles_use_nearest_rank(self):
        self.assertEqual(percentiles([1,2,3,4]),{"p50":2,"p90":4,"p95":4})
        self.assertEqual(percentiles([]),{"p50":None,"p90":None,"p95":None})

    def test_reproducible(self):
        self.assertEqual(list(generate()),list(generate()))
    def test_geometry(self):
        frames=list(generate("single",150,noise=False))
        self.assertEqual(frames[0]["frame"]["targets"],[])
        first=next(s for s in frames if s["frame"]["targets"])
        self.assertLessEqual(first["frame"]["targets"][0]["range_m"],150)
        self.assertGreater(first["frame"]["targets"][0]["closing_mps"],16)
    def test_range(self):
        a=run("single",25,noise=False)["samples"]
        b=run("single",150,noise=False)["samples"]
        self.assertGreater(next(i for i,s in enumerate(a) if s["assessment"]["closing_count"]),next(i for i,s in enumerate(b) if s["assessment"]["closing_count"]))
    def test_scenarios(self):
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario):
                result=run(scenario,150,noise=False)
                self.assertEqual(len(result["samples"]),201)
                self.assertTrue(all("assessment" in s for s in result["samples"]))
    def test_dropout(self):
        s=run("dropout",150,noise=False)["samples"]
        self.assertEqual(s[0]["assessment"]["reason"],"no_frame")
        self.assertNotEqual(s[44]["assessment"]["state"],"FAULT")
        self.assertEqual(s[45]["assessment"]["reason"],"stale")
        self.assertNotEqual(s[80]["assessment"]["state"],"FAULT")
    def test_sensor_fault(self):
        s=run("unhealthy")["samples"]
        self.assertEqual(s[40]["assessment"]["reason"],"unhealthy")
        self.assertEqual(s[80]["assessment"]["reason"],"none")
    def test_empty_and_receding(self):
        for scenario in ["empty","matching"]:
            self.assertTrue(all(s["assessment"]["state"]=="NO_DETECTION" for s in run(scenario,noise=False)["samples"]))
    def test_multi(self):
        self.assertTrue(any(s["assessment"]["closing_count"]>=2 for s in run("multiple")["samples"]))
    def test_cli_invalid(self):
        lines=["0 0 1 17","0 0 1 1 -1 20 10","0 0 1 1 1 NaN 10","0 0 1 0 extra","-1 NONE","0 0 2 0","0 0 1 1 1 20","0 NONE"]
        proc=subprocess.run(["./build/engine_cli"],input="\n".join(lines)+"\n",text=True,capture_output=True,check=True)
        result=[json.loads(x) for x in proc.stdout.splitlines()]
        self.assertEqual(len(result),len(lines))
        self.assertTrue(all(r["state"]=="FAULT" for r in result))
        self.assertEqual(result[-1]["reason"],"no_frame")

    def test_cli_deterministic_fuzz(self):
        rng=random.Random(20261215)
        alphabet=string.ascii_letters+string.digits+" +-._\t"
        inputs=["".join(rng.choice(alphabet) for _ in range(rng.randint(0,256))) for _ in range(500)]
        inputs.extend(["9"*1024,"0 NONE extra","0 0 1 17","0 0 1 1 1 NaN 2"])
        proc=subprocess.run(["./build/engine_cli"],input="\n".join(inputs)+"\n",text=True,
                            capture_output=True,check=True,timeout=5)
        outputs=[json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual(len(outputs),len(inputs))
        for result in outputs:
            self.assertIn(result["state"],{"NO_DETECTION","DETECTED","APPROACHING","HIGH","IMMINENT","FAULT"})
            self.assertIn(result["reason"],{"none","no_frame","unhealthy","future","stale","invalid"})
    def test_bad_args(self):
        with self.assertRaises(ValueError): list(generate("unknown"))
        with self.assertRaises(ValueError): list(generate(range_m=900))
