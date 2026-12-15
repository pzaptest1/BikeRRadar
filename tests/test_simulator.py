import json
import subprocess
import unittest
from simulator.model import generate, encode, SCENARIOS
from simulator.run import run

class Tests(unittest.TestCase):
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
    def test_bad_args(self):
        with self.assertRaises(ValueError): list(generate("unknown"))
        with self.assertRaises(ValueError): list(generate(range_m=900))
