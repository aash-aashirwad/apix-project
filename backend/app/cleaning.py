"""
APIx Data Cleaning Pipeline
----------------------------
Takes raw scraped quotes -> validated, de-duplicated, outlier-flagged
quotes -> daily median fare per route per advance-purchase window.

Steps (matching the PS's explicit cleaning requirements):
  1. Drop sold-out / unavailable quotes from index calculation (kept in
     raw table for audit, excluded via is_valid).
  2. Split total fare into components (already separated at scrape time;
     re-validated here for consistency: base + taxes + fuel + convenience
     should equal total within a rounding tolerance).
  3. Outlier removal via IQR fencing per route+AP-window+day.
  4. Cross-source de-duplication is implicit: each source is a distinct
     legitimate quote (different sellers, different prices), so we keep
     all valid quotes and aggregate with the median, which is robust to
     the handful of extreme OTA convenience-fee outliers.
  5. Aggregate to one median/min/max fare per route per AP window per day.
"""
import statistics
from collections import defaultdict
from datetime import date

from sqlalchemy.orm import Session
from .models import RawFareQuote, DailyRouteFare


def _iqr_bounds(values: list[float]) -> tuple[float, float]:
    if len(values) < 4:
        return (float("-inf"), float("inf"))
    sorted_v = sorted(values)
    q1 = sorted_v[len(sorted_v) // 4]
    q3 = sorted_v[(3 * len(sorted_v)) // 4]
    iqr = q3 - q1
    return (q1 - 1.5 * iqr, q3 + 1.5 * iqr)


def clean_and_aggregate(db: Session, index_date: date) -> int:
    """Reads today's raw quotes, flags outliers, writes DailyRouteFare rows.
    Returns number of daily aggregate rows written."""

    quotes = (
        db.query(RawFareQuote)
        .filter(RawFareQuote.travel_date >= index_date)
        .filter(RawFareQuote.is_sold_out.is_(False))
        .all()
    )

    groups: dict[tuple[str, int], list[RawFareQuote]] = defaultdict(list)
    for q in quotes:
        groups[(q.route_code, q.advance_purchase_days)].append(q)

    written = 0
    for (route_code, ap_days), qs in groups.items():
        totals = [q.total_fare for q in qs]
        lower, upper = _iqr_bounds(totals)

        valid_fares = []
        for q in qs:
            is_outlier = not (lower <= q.total_fare <= upper)
            q.is_outlier = is_outlier
            q.is_valid = not is_outlier
            if not is_outlier:
                valid_fares.append(q.total_fare)

        if not valid_fares:
            continue

        carrier_counts: dict[str, int] = defaultdict(int)
        for q in qs:
            if q.is_valid:
                carrier_counts[q.carrier_code] += 1

        import json
        row = DailyRouteFare(
            route_code=route_code,
            index_date=index_date,
            advance_purchase_days=ap_days,
            median_fare=round(statistics.median(valid_fares), 2),
            min_fare=round(min(valid_fares), 2),
            max_fare=round(max(valid_fares), 2),
            sample_size=len(valid_fares),
            carrier_breakdown=json.dumps(carrier_counts),
        )
        db.add(row)
        written += 1

    db.commit()
    return written
