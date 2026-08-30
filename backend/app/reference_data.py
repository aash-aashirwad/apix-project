"""
Real-world reference data for backtesting APIx against actual published
government figures — not synthetic self-comparison.

Source: Rajya Sabha written reply, Minister of State for Civil Aviation
Murlidhar Mohol, 28 July 2026. DGCA observed an approximate 20.5% increase
in average airfare across 72 (undisclosed) domestic sectors, comparing
June 2026 to March 2025.
  https://www.millenniumpost.in/business/avg-airfare-on-72-domestic-routes-rose-205-in-june-dgca-data-669983

This is the only granular, citable, government-sourced airfare change
figure publicly available for this period — DGCA does not publish a clean
downloadable monthly average-fare time series (unlike the US DOT's
quarterly Domestic Airline Fares Consumer Report). That gap is exactly
the market failure PS26056 exists to solve, so a single anchor point,
honestly labelled, is what a real deployment would validate against too
until DGCA (or APIx's own accumulated history) provides a longer series.
"""
from datetime import date

DGCA_REFERENCE_POINTS = [
    {
        "label": "DGCA 72-sector average fare change, Jun 2026 vs Mar 2025",
        "period_start": date(2025, 3, 1),
        "period_end": date(2026, 6, 30),
        "pct_change": 20.5,
        "source": "Rajya Sabha written reply, Minister of State for Civil Aviation "
                   "Murlidhar Mohol, 28 July 2026",
        "source_url": "https://www.millenniumpost.in/business/avg-airfare-on-72-domestic-routes-rose-205-in-june-dgca-data-669983",
        "coverage": "72 undisclosed domestic sectors (route-level detail not published by DGCA)",
        "caveat": "Route composition doesn't necessarily match APIx's 10-route basket, "
                  "and DGCA's own methodology isn't published — this is a directional "
                  "sanity check, not a precise ground truth.",
    },
]


def validate_against_dgca(apix_pct_change_over_period: float, tolerance_pct_points: float = 15.0) -> dict:
    """
    Compares an APIx-implied percentage change over a comparable period against
    the nearest DGCA reference point. Returns a structured verdict rather than
    a pass/fail, because the two series aren't measuring identical baskets —
    the PS itself only asks for comparison, not exact reconciliation.
    """
    ref = DGCA_REFERENCE_POINTS[0]
    diff = abs(apix_pct_change_over_period - ref["pct_change"])
    return {
        "reference": ref["label"],
        "reference_pct_change": ref["pct_change"],
        "apix_pct_change": round(apix_pct_change_over_period, 2),
        "absolute_difference_points": round(diff, 2),
        "within_tolerance": diff <= tolerance_pct_points,
        "tolerance_pct_points": tolerance_pct_points,
        "source": ref["source"],
        "source_url": ref["source_url"],
        "caveat": ref["caveat"],
    }
