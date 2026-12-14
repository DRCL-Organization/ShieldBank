import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from stress.load_test import run_load_test


def test_load_test_counts_200_and_429_responses():
    lock = threading.Lock()
    counter = {'hits': 0}

    class RateLimitedHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            with lock:
                counter['hits'] += 1
                code = 200 if counter['hits'] <= 10 else 429
            self.send_response(code)
            self.end_headers()
            self.wfile.write(b'{}')

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(('127.0.0.1', 0), RateLimitedHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        summary = run_load_test(
            f'http://127.0.0.1:{port}',
            path='/api/me/',
            total_requests=25,
            workers=5,
        )
    finally:
        server.shutdown()
        server.server_close()

    assert summary.total_requests == 25
    assert summary.errors == 0
    assert summary.status_counts == {200: 10, 429: 15}
    assert summary.avg_latency_ms >= 0
