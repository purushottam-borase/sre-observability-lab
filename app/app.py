
import random, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

REQS = Counter("http_requests_total", "Requests", ["path", "status"])
LAT = Histogram("http_request_duration_seconds", "Latency", ["path"],
                buckets=[0.05, 0.1, 0.25, 0.3, 0.5, 1, 2, 5])
INFLIGHT = Gauge("http_inflight_requests", "In-flight requests (saturation proxy)")

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        # /metrics is scrape traffic, not user traffic: never count it in the SLI.
        if self.path == "/metrics":
            body = generate_latest()
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(body)
            return
        INFLIGHT.inc(); start = time.time()
        status = 200
        try:
            if self.path == "/slow":
                time.sleep(random.uniform(0.4, 1.2))
            if self.path == "/error" or random.random() < 0.02:
                status = 500
            body = b'{"status":"ok"}' if status == 200 else b'{"status":"error"}'
            self.send_response(status); self.end_headers(); self.wfile.write(body)
        finally:
            LAT.labels(self.path).observe(time.time() - start)
            REQS.labels(self.path, str(status)).inc(); INFLIGHT.dec()
    def log_message(self, *a): pass

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), H).serve_forever()
