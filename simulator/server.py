"""Local development server; fixed static files and allowlisted scenario parameters."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from simulator.model import PROFILE_INTERVAL_MS, SCENARIOS
from simulator.run import run

WEB=Path(__file__).resolve().parents[1]/"web"
STATIC={"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),"/style.css":("style.css","text/css")}
class Handler(BaseHTTPRequestHandler):
    def send(self,code,body,mime):
        self.send_response(code)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        url=urlsplit(self.path)
        if url.path in STATIC:
            file,mime=STATIC[url.path]
            self.send(200,(WEB/file).read_bytes(),mime)
            return
        if url.path=="/api/simulate":
            try:
                q=parse_qs(url.query,keep_blank_values=True,max_num_fields=11)
                allowed={"scenario","range","noise","seed","duration","dt_ms","miss_probability",
                         "false_detection_probability","latency_ms","jitter_ms","profile"}
                if set(q)-allowed or any(len(v)!=1 for v in q.values()):
                    raise ValueError()
                scenario=q.get("scenario",["single"])[0]
                range_m=int(q.get("range",["150"])[0])
                seed=int(q.get("seed",["7"])[0])
                noise=q.get("noise",["1"])[0]
                duration=float(q.get("duration",["20"])[0])
                profile=q.get("profile",["generic"])[0]
                if profile not in PROFILE_INTERVAL_MS:
                    raise ValueError()
                dt_ms=int(q.get("dt_ms",[PROFILE_INTERVAL_MS[profile]])[0])
                miss_probability=float(q.get("miss_probability",["0"])[0])
                false_detection_probability=float(q.get("false_detection_probability",["0"])[0])
                latency_ms=int(q.get("latency_ms",["0"])[0])
                jitter_ms=int(q.get("jitter_ms",["0"])[0])
                if scenario not in SCENARIOS or range_m not in (25,50,100,150) or noise not in ("0","1") or not 0<=seed<=2**31-1:
                    raise ValueError()
                if not 0<duration<=60 or not 20<=dt_ms<=1000 or not 0<=miss_probability<=1 or not 0<=false_detection_probability<=1:
                    raise ValueError()
                if not 0<=latency_ms<=60000 or not 0<=jitter_ms<=60000:
                    raise ValueError()
            except ValueError:
                self.send(400,b'{"error":"Invalid scenario parameters"}',"application/json")
                return
            try:
                body=json.dumps(run(scenario,range_m,seed,noise=="1",duration_s=duration,dt_ms=dt_ms,
                                    miss_probability=miss_probability,false_detection_probability=false_detection_probability,
                                    latency_ms=latency_ms,jitter_ms=jitter_ms,profile=profile),allow_nan=False).encode()
                self.send(200,body,"application/json")
            except Exception as exc:
                self.log_error("Simulation failed: %s",type(exc).__name__)
                self.send(500,b'{"error":"Engine unavailable; run make first"}',"application/json")
            return
        self.send(404,b"Not found","text/plain")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--host",default="127.0.0.1")
    p.add_argument("--port",type=int,default=8080)
    a=p.parse_args()
    server=ThreadingHTTPServer((a.host,a.port),Handler)
    print(f"VeloRadar lab listening on http://{a.host}:{a.port}",flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
