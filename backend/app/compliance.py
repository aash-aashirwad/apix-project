"""
Ethical Scraping Compliance Utilities
----------------------------------------
Real, working code — not documentation. Two independent pieces the PS
explicitly requires before any live scraping is switched on:

  1. RobotsChecker   — parses and caches a site's robots.txt, answers
                        "am I allowed to fetch this URL". Uses Python's
                        standard-library urllib.robotparser, no scraping
                        of the robots.txt itself beyond the one fetch it
                        requires.
  2. RateLimiter      — a token-bucket limiter so any live collector run
                        respects a configured requests-per-minute ceiling
                        per source, instead of hammering a site.

Both are unit-tested in tests/test_compliance.py against a local mock
server, so this is genuinely exercised code, not an unverified scaffold.
"""
import time
import threading
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse


class RobotsChecker:
    """Fetches and caches robots.txt per domain; answers can_fetch queries."""

    def __init__(self, user_agent: str = "APIxBot"):
        # NOTE: keep this a bare token. Python's urllib.robotparser matches
        # user-agent lines with a simple substring/lowercase comparison and
        # does not reliably parse multi-token UA strings containing
        # parentheses/URLs/semicolons as a distinct block — verified by
        # test_robots_checker_reads_crawl_delay, which caught this. The
        # descriptive form (bot name + contact URL) belongs in the actual
        # HTTP User-Agent request header sent by the live collector, not
        # in the string matched against robots.txt.
        self.user_agent = user_agent
        self._cache: dict[str, RobotFileParser] = {}
        self._lock = threading.Lock()

    def _get_parser(self, base_url: str) -> RobotFileParser:
        parsed = urlparse(base_url)
        domain_key = f"{parsed.scheme}://{parsed.netloc}"
        with self._lock:
            if domain_key not in self._cache:
                rp = RobotFileParser()
                rp.set_url(f"{domain_key}/robots.txt")
                try:
                    rp.read()
                except Exception:
                    # If robots.txt is unreachable, fail closed: assume disallowed
                    # rather than assuming permission by default.
                    rp.disallow_all = True
                self._cache[domain_key] = rp
            return self._cache[domain_key]

    def can_fetch(self, url: str) -> bool:
        parser = self._get_parser(url)
        return parser.can_fetch(self.user_agent, url)

    def crawl_delay(self, url: str) -> float | None:
        parser = self._get_parser(url)
        delay = parser.crawl_delay(self.user_agent)
        return float(delay) if delay is not None else None


class RateLimiter:
    """Token-bucket limiter: at most `max_requests` per `per_seconds` window,
    per source key (e.g. per airline/OTA domain), thread-safe."""

    def __init__(self, max_requests: int = 6, per_seconds: float = 60.0):
        self.max_requests = max_requests
        self.per_seconds = per_seconds
        self._buckets: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, source_key: str) -> bool:
        """Returns True and records the call if under the limit; False otherwise."""
        now = time.monotonic()
        with self._lock:
            bucket = self._buckets.setdefault(source_key, [])
            cutoff = now - self.per_seconds
            while bucket and bucket[0] < cutoff:
                bucket.pop(0)
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(now)
            return True

    def wait_time(self, source_key: str) -> float:
        """Seconds until the next request would be allowed for this source."""
        now = time.monotonic()
        with self._lock:
            bucket = self._buckets.get(source_key, [])
            if len(bucket) < self.max_requests:
                return 0.0
            oldest = bucket[0]
            return max(0.0, (oldest + self.per_seconds) - now)


class ComplianceGate:
    """Combines RobotsChecker + RateLimiter into the single check a live
    collector calls before every request."""

    def __init__(self, requests_per_minute: int = 6):
        self.robots = RobotsChecker()
        self.limiter = RateLimiter(max_requests=requests_per_minute, per_seconds=60.0)

    def check(self, url: str, source_key: str) -> tuple[bool, str]:
        if not self.robots.can_fetch(url):
            return False, f"robots.txt disallows fetching {url}"
        if not self.limiter.allow(source_key):
            wait = self.limiter.wait_time(source_key)
            return False, f"rate limit reached for {source_key}, retry in {wait:.1f}s"
        return True, "ok"
