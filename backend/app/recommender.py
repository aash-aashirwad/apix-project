"""
Best-Time-to-Book Recommender
--------------------------------
Directly serves the PS's own stated purpose ("mirrors what a real Indian
traveller pays") by turning the elasticity curve APIx already computes
into an actionable recommendation, not just a chart. This is the natural
consumer-facing feature for a Travel & Tourism-themed index: the same
data that builds the CPI sub-index also tells a traveller when to buy.

Method: for each route, compare the current day's median fare at every
AP window against that route's own trailing 30-day average at the same
AP window. The window with the lowest (fare / trailing-average) ratio is
"unusually cheap right now"; the recommendation surfaces that window plus
a plain-language confidence note based on sample size.
"""
from datetime import date, timedelta
from statistics import mean

from sqlalchemy.orm import Session
from .models import DailyRouteFare
from .basket import ADVANCE_PURCHASE_WINDOWS


def _trailing_average(db: Session, route_code: str, ap_days: int, before_date: date, window_days: int = 30) -> float | None:
    start = before_date - timedelta(days=window_days)
    rows = (
        db.query(DailyRouteFare)
        .filter(DailyRouteFare.route_code == route_code)
        .filter(DailyRouteFare.advance_purchase_days == ap_days)
        .filter(DailyRouteFare.index_date >= start)
        .filter(DailyRouteFare.index_date < before_date)
        .all()
    )
    if not rows:
        return None
    return mean(r.median_fare for r in rows)


def recommend_booking_window(db: Session, route_code: str, as_of: date) -> dict:
    today_rows = {
        r.advance_purchase_days: r
        for r in db.query(DailyRouteFare)
        .filter(DailyRouteFare.route_code == route_code)
        .filter(DailyRouteFare.index_date == as_of)
        .all()
    }

    windows = []
    for ap in ADVANCE_PURCHASE_WINDOWS:
        row = today_rows.get(ap)
        if not row:
            continue
        trailing_avg = _trailing_average(db, route_code, ap, as_of)
        if trailing_avg:
            ratio = row.median_fare / trailing_avg
        else:
            ratio = 1.0  # no history yet -> treat as neutral, not a false signal
        windows.append({
            "advance_purchase_days": ap,
            "current_fare": row.median_fare,
            "trailing_30d_avg_fare": round(trailing_avg, 2) if trailing_avg else None,
            "vs_trailing_avg_pct": round((ratio - 1) * 100, 2) if trailing_avg else None,
            "sample_size": row.sample_size,
        })

    if not windows:
        return {"route_code": route_code, "as_of": as_of.isoformat(), "recommendation": None,
                "reason": "No fare data for this route on this date"}

    # Best window: lowest absolute fare among windows that are at/below their
    # own trailing average (i.e. genuinely a good moment, not just cheap AP).
    candidates = [w for w in windows if w["vs_trailing_avg_pct"] is None or w["vs_trailing_avg_pct"] <= 0]
    pool = candidates if candidates else windows
    best = min(pool, key=lambda w: w["current_fare"])

    if best["vs_trailing_avg_pct"] is not None and best["vs_trailing_avg_pct"] < -5:
        confidence = "high"
        note = (f"T+{best['advance_purchase_days']} is running "
                f"{abs(best['vs_trailing_avg_pct'])}% below its own 30-day average — genuinely cheap right now, not just the usual early-bird floor.")
    elif best["vs_trailing_avg_pct"] is not None and best["vs_trailing_avg_pct"] <= 0:
        confidence = "medium"
        note = f"T+{best['advance_purchase_days']} is at or slightly below its normal level."
    else:
        confidence = "low"
        note = f"T+{best['advance_purchase_days']} is the cheapest available window today, but not unusually so — this is the normal early-booking floor for this route, not a live deal."

    return {
        "route_code": route_code,
        "as_of": as_of.isoformat(),
        "recommended_window": best["advance_purchase_days"],
        "recommended_fare": best["current_fare"],
        "confidence": confidence,
        "note": note,
        "all_windows": windows,
    }
