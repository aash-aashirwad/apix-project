import time
import threading
import http.server
import socketserver
import pytest

from app.compliance import RobotsChecker, RateLimiter, ComplianceGate


ROBOTS_TXT = b"""User-agent: *
Disallow: /private/
Allow: /

User-agent: APIxBot
Crawl-delay: 2
Disallow: /private/
"""


class _RobotsHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/robots.txt":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(ROBOTS_TXT)
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

    def log_message(self, *args):
        pass  # silence test server logging


@pytest.fixture(scope="module")
def mock_server():
    server = socketserver.TCPServer(("127.0.0.1", 0), _RobotsHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{port}"
    server.shutdown()


def test_robots_checker_allows_permitted_path(mock_server):
    checker = RobotsChecker()
    assert checker.can_fetch(f"{mock_server}/search?route=DEL-BOM") is True


def test_robots_checker_disallows_private_path(mock_server):
    checker = RobotsChecker()
    assert checker.can_fetch(f"{mock_server}/private/internal") is False


def test_robots_checker_reads_crawl_delay(mock_server):
    checker = RobotsChecker()
    delay = checker.crawl_delay(f"{mock_server}/search")
    assert delay == 2.0


def test_robots_checker_fails_closed_on_unreachable_domain():
    checker = RobotsChecker()
    # Port 1 is a reserved, always-unreachable port -> must fail closed (disallow)
    assert checker.can_fetch("http://127.0.0.1:1/anything") is False


def test_rate_limiter_allows_up_to_max():
    limiter = RateLimiter(max_requests=3, per_seconds=60)
    assert limiter.allow("source-a") is True
    assert limiter.allow("source-a") is True
    assert limiter.allow("source-a") is True
    assert limiter.allow("source-a") is False  # 4th call within window is blocked


def test_rate_limiter_is_per_source_key():
    limiter = RateLimiter(max_requests=1, per_seconds=60)
    assert limiter.allow("source-a") is True
    assert limiter.allow("source-b") is True  # independent bucket
    assert limiter.allow("source-a") is False


def test_rate_limiter_wait_time_positive_when_blocked():
    limiter = RateLimiter(max_requests=1, per_seconds=5)
    limiter.allow("source-a")
    wait = limiter.wait_time("source-a")
    assert 0 < wait <= 5


def test_compliance_gate_blocks_disallowed_path(mock_server):
    gate = ComplianceGate(requests_per_minute=10)
    ok, reason = gate.check(f"{mock_server}/private/internal", source_key="mock")
    assert ok is False
    assert "robots.txt" in reason


def test_compliance_gate_allows_then_rate_limits(mock_server):
    gate = ComplianceGate(requests_per_minute=2)
    ok1, _ = gate.check(f"{mock_server}/search", source_key="mock2")
    ok2, _ = gate.check(f"{mock_server}/search", source_key="mock2")
    ok3, reason3 = gate.check(f"{mock_server}/search", source_key="mock2")
    assert ok1 is True
    assert ok2 is True
    assert ok3 is False
    assert "rate limit" in reason3
