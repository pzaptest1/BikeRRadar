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
    def test_rejections(self):
        for path,code in [("/api/simulate?range=99",400),("/api/simulate?scenario=single&scenario=empty",400),("/api/simulate?file=secret",400),("/../README.md",404)]:
            with self.assertRaises(HTTPError) as cm: urlopen(self.url+path,timeout=5)
            self.assertEqual(cm.exception.code,code)
