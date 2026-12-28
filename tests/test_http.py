from http.server import ThreadingHTTPServer
import json
import threading
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from simulator.server import Handler

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url="http://127.0.0.1:"+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
    def test_static(self):
        for path,needle in [("/",b"Virtual radar lab"),("/style.css",b".workspace"),("/app.js",b"drawRoad")]:
            with urlopen(self.url+path,timeout=5) as r:
                self.assertIn(needle,r.read())
                self.assertEqual(r.headers["X-Content-Type-Options"],"nosniff")
    def test_simulate(self):
        with urlopen(self.url+"/api/simulate?scenario=dropout&range=50&noise=0",timeout=5) as r:
            data=json.load(r)
            self.assertEqual(data["range_m"],50)
            self.assertEqual(data["samples"][45]["assessment"]["reason"],"stale")
    def test_walk_preset(self):
        query = "scenario=matching&range=100&noise=0&profile=ld2451-walk"
        with urlopen(self.url + "/api/simulate?" + query, timeout=5) as response:
            data = json.load(response)
        self.assertEqual(data["profile"], "ld2451-walk")
        self.assertEqual(data["dt_ms"], 140)
        sample = data["samples"][1]
        self.assertEqual(sample["now_ms"], 140)
        for truth, target in zip(sample["truth"], sample["frame"]["targets"]):
            self.assertEqual(target["range_m"], round(truth["range_m"]))
            self.assertAlmostEqual(target["closing_mps"] * 3.6, round(truth["closing_mps"] * 3.6))
        self.assertLess(sample["frame"]["targets"][1]["closing_mps"], 0)

    def test_fault_controls(self):
        query="scenario=empty&duration=1&dt_ms=100&false_detection_probability=1&latency_ms=600&jitter_ms=0"
        with urlopen(self.url+"/api/simulate?"+query,timeout=5) as response:
            data=json.load(response)
        self.assertGreater(data["metrics"]["false_detection_samples"],0)
        with self.assertRaises(HTTPError) as cm:
            urlopen(self.url+"/api/simulate?miss_probability=2",timeout=5)
        self.assertEqual(cm.exception.code,400)
        cm.exception.close()
    def test_rejections(self):
        for path,code in [("/api/simulate?range=99",400),("/api/simulate?scenario=single&scenario=empty",400),("/api/simulate?file=secret",400),("/../README.md",404)]:
            with self.assertRaises(HTTPError) as cm: urlopen(self.url+path,timeout=5)
            self.assertEqual(cm.exception.code,code)
            cm.exception.close()
