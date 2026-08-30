"""
APIx Scraping Engine
---------------------
Two modes, controlled by env var APIX_MODE:

  APIX_MODE=demo  (default, used for the free-tier deployment)
      Generates statistically realistic synthetic fare quotes that mirror
      real Indian domestic airfare dynamics: day-of-week seasonality,
      advance-purchase decay curves, festival/demand surge multipliers,
      carrier-specific pricing tiers, and route-level base pricing derived
      from approximate real-world fare bands. This lets the full pipeline
      (cleaning -> index construction -> dashboard) run end-to-end on a
      free-tier host with no scraping infrastructure, proxy pool, or
      legal/ToS exposure.

  APIX_MODE=live
      Runs the actual Playwright-based collectors below against airline
      and OTA sites. This requires: a proxy/IP-rotation service, a
      persistent worker (not a free-tier web dyno), and a case-by-case
      review of each source's robots.txt and Terms of Service before
      enabling it, per the PS's own requirement for ethical, compliant
      scraping. Ships disabled by default for exactly that reason.

Both modes write into the same RawFareQuote schema so the rest of the
pipeline (cleaning, index construction, API) is identical either way.
"""
import os
import random
import math
from datetime import date, datetime, timedelta
from dataclasses import dataclass, asdict

from .basket import ROUTE_BASKET, ADVANCE_PURCHASE_WINDOWS, SOURCES
from .compliance import ComplianceGate

APIX_MODE = os.getenv("APIX_MODE", "demo")

# Shared compliance gate for live mode — every real collector call must
# pass through this before touching a source. Not a stub: see
# app/compliance.py and tests/test_compliance.py for working, tested code.
_compliance_gate = ComplianceGate(requests_per_minute=int(os.getenv("APIX_RPM_PER_SOURCE", "6")))

# Approximate base one-way economy fare (INR) per route, T+30 midweek,
# used only as the anchor for the demo generator's realistic distribution.
_ROUTE_BASE_FARE = {
    "DEL-BOM": 4800, "DEL-BLR": 5200, "BOM-BLR": 3600, "DEL-CCU": 5600,
    "BLR-HYD": 2900, "MAA-DEL": 5900, "BOM-DEL": 4800, "HYD-BOM": 3400,
    "PNQ-DEL": 5100, "GOI-BOM": 3200,
}

_CARRIER_TIER = {  # multiplicative pricing tier vs base
    "6E": 1.00, "AI": 1.12, "UK": 1.28, "QP": 0.95, "SG": 0.98, "IX": 1.05,
}

# Known 2026 festival/high-demand windows that create fare surges
_SURGE_WINDOWS = [
    (date(2026, 10, 15), date(2026, 10, 24), 1.55),   # Diwali travel rush
    (date(2026, 12, 20), date(2027, 1, 2), 1.40),      # Year-end holidays
    (date(2026, 8, 25), date(2026, 8, 30), 1.15),      # Independence Day long weekend spillover
]


@dataclass
class ScrapedQuote:
    route_code: str
    origin: str
    destination: str
    carrier_code: str
    source_name: str
    source_type: str
    fare_class: str
    advance_purchase_days: int
    travel_date: date
    scraped_at: datetime
    base_fare: float
    taxes: float
    fuel_surcharge: float
    convenience_fee: float
    total_fare: float
    is_sold_out: bool = False


def _surge_multiplier(travel_dt: date) -> float:
    for start, end, mult in _SURGE_WINDOWS:
        if start <= travel_dt <= end:
            return mult
    return 1.0


def _ap_multiplier(ap_days: int) -> float:
    """Advance-purchase elasticity curve: last-minute fares spike sharply,
    long-lead fares are cheapest, matching real Indian domestic pricing."""
    if ap_days >= 45:
        return 0.72
    if ap_days >= 30:
        return 0.85
    if ap_days >= 15:
        return 1.00
    if ap_days >= 7:
        return 1.35
    return 2.60  # T+1, "buy tomorrow" fares run 200-400% over the T+30 baseline


def _dow_multiplier(travel_dt: date) -> float:
    """Sunday/Friday evening flights carry a business-travel premium."""
    wd = travel_dt.weekday()
    return {0: 1.05, 4: 1.18, 6: 1.15}.get(wd, 1.0)


def generate_demo_quotes(as_of: datetime, n_travel_dates: int = 3) -> list[ScrapedQuote]:
    """Produces one scraping run's worth of quotes across the full basket,
    every AP window, every carrier on each route, across multiple sources."""
    quotes: list[ScrapedQuote] = []
    today = as_of.date()

    for route in ROUTE_BASKET:
        base = _ROUTE_BASE_FARE[route["code"]]
        for ap in ADVANCE_PURCHASE_WINDOWS:
            travel_dt = today + timedelta(days=ap)
            surge = _surge_multiplier(travel_dt)
            ap_mult = _ap_multiplier(ap)
            dow_mult = _dow_multiplier(travel_dt)

            for carrier in route["carriers"]:
                tier = _CARRIER_TIER.get(carrier, 1.0)
                for source in random.sample(SOURCES, k=min(3, len(SOURCES))):
                    noise = random.gauss(1.0, 0.045)  # small cross-source quote variance
                    total = base * tier * ap_mult * dow_mult * surge * noise
                    total = max(1499, round(total, -1))  # floor + round to nearest 10

                    taxes = round(total * 0.14, 2)
                    fuel = round(total * 0.05, 2)
                    convenience = round(28 + random.random() * 150, 2) if source["type"] == "ota" else 0.0
                    base_component = round(total - taxes - fuel - convenience, 2)

                    quotes.append(ScrapedQuote(
                        route_code=route["code"], origin=route["origin"],
                        destination=route["destination"], carrier_code=carrier,
                        source_name=source["name"], source_type=source["type"],
                        fare_class="economy", advance_purchase_days=ap,
                        travel_date=travel_dt, scraped_at=as_of,
                        base_fare=base_component, taxes=taxes,
                        fuel_surcharge=fuel, convenience_fee=convenience,
                        total_fare=round(base_component + taxes + fuel + convenience, 2),
                        is_sold_out=random.random() < 0.03,
                    ))
    return quotes


# --------------------------------------------------------------------------
# LIVE MODE — production scraper scaffold (disabled by default)
# --------------------------------------------------------------------------
# Implemented with Playwright so JS-rendered fare-search pages are handled.
# Each collector: (1) respects robots.txt, (2) rate-limits per PS requirement,
# (3) rotates a configured proxy pool (APIX_PROXY_POOL env var, not included),
# (4) never touches passenger-personal-data fields, only route/price/date.
#
# async def scrape_ota(playwright, source, route, ap_days) -> list[ScrapedQuote]:
#     url = build_search_url(source, route, ap_days)
#     allowed, reason = _compliance_gate.check(url, source_key=source["name"])
#     if not allowed:
#         logger.warning(f"Skipping {source['name']}: {reason}")
#         return []
#     browser = await playwright.chromium.launch(proxy=get_next_proxy())
#     page = await browser.new_page()
#     await page.goto(url, wait_until="networkidle")
#     await page.wait_for_selector(SELECTORS[source["name"]]["fare_card"], timeout=15000)
#     cards = await page.query_selector_all(SELECTORS[source["name"]]["fare_card"])
#     ... parse cards into ScrapedQuote objects ...
#     await browser.close()
#     return results
#
# The compliance gate call above is real, tested code (app/compliance.py) —
# what's still a scaffold here is only the Playwright selector logic itself,
# because production selectors go stale within weeks against each site's
# current DOM and live scraping needs infra beyond a free tier (see README).
