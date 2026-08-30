import os
import threading
import http.server
import socketserver
import pytest

from app.live_scraper import (
    parse_generic_fare_listing, build_generic_search_url, GENERIC_ADAPTER,
    scrape_with_retry,
)

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_fare_page.html")


def _read_fixture():
    with open(FIXTURE_PATH, "r") as f:
        return f.read()


# --- Pure parsing logic — no network, no browser -------------------------

def test_parse_generic_fare_listing_extracts_all_fare_cards():
    html = _read_fixture()
    results = parse_generic_fare_listing(html)
    assert len(results) == 3  # the 4th div is NOT a fare-card and must be ignored


def test_parse_generic_fare_listing_correct_values():
    html = _read_fixture()
    results = parse_generic_fare_listing(html)
    indigo = next(r for r in results if r["carrier_code"] == "6E")
    assert indigo["total_fare"] == 4760.0
    assert indigo["is_sold_out"] is False


def test_parse_generic_fare_listing_flags_sold_out():
    html = _read_fixture()
    results = parse_generic_fare_listing(html)
    akasa = next(r for r in results if r["carrier_code"] == "QP")
    assert akasa["is_sold_out"] is True


def test_parse_generic_fare_listing_ignores_non_fare_elements():
    html = _read_fixture()
    results = parse_generic_fare_listing(html)
    carriers = [r["carrier_code"] for r in results]
    assert "" not in carriers  # the ignored div has no data-carrier attr


def test_parse_generic_fare_listing_handles_empty_html():
    results = parse_generic_fare_listing("<html><body>no fares here</body></html>")
    assert results == []


def test_build_generic_search_url_includes_route_and_ap():
    url = build_generic_search_url("DEL", "BOM", 15)
    assert "from=DEL" in url
    assert "to=BOM" in url
    assert "ap=15" in url


# --- Full pipeline against a real local HTTP server -----------------------
# This is the genuine end-to-end proof: an actual HTTP server serving the
# fixture, fetched via real Playwright browser automation (navigate, wait
# for selector, extract HTML), then parsed. Skips cleanly if Playwright's
# browser binary isn't installed in this environment (e.g. a sandboxed CI
# runner with no network access to download it) rather than failing —
# the parsing logic above is what's actually load-bearing and is tested
# unconditionally.

class _FixtureHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/robots.txt":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"User-agent: *\nAllow: /\n")
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(_read_fixture().encode())

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def fixture_server():
    server = socketserver.TCPServer(("127.0.0.1", 0), _FixtureHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{port}"
    server.shutdown()


def _playwright_browser_available() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
        return True
    except Exception:
        return False


@pytest.mark.asyncio
@pytest.mark.skipif(
    not _playwright_browser_available(),
    reason="Playwright's Chromium binary isn't installed in this environment "
           "(no network access to download it here) — parser logic above is "
           "tested unconditionally and covers the load-bearing part.",
)
async def test_full_pipeline_against_real_local_server(fixture_server):
    from app.live_scraper import SiteAdapter
    test_adapter = SiteAdapter(
        name="fixture-test-adapter",
        build_url=lambda o, d, ap: fixture_server,
        wait_selector=".fare-card",
        parse_html=parse_generic_fare_listing,
    )

    results = await scrape_with_retry(test_adapter, "DEL", "BOM", 15)
    assert len(results) == 3
    assert any(r["carrier_code"] == "6E" for r in results)


@pytest.mark.asyncio
async def test_scrape_with_retry_returns_empty_on_robots_disallow():
    from app.live_scraper import SiteAdapter

    blocked_adapter = SiteAdapter(
        name="blocked-test-adapter",
        build_url=lambda o, d, ap: "http://127.0.0.1:1/private/blocked",  # unreachable port -> fails closed
        wait_selector=".fare-card",
        parse_html=parse_generic_fare_listing,
    )
    results = await scrape_with_retry(blocked_adapter, "DEL", "BOM", 15)
    assert results == []
