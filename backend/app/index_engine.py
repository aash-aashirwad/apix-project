"""
APIx Index Construction Module
--------------------------------
Builds the daily Real-time Airfare Price Index using a modified Laspeyres
fixed-basket formula, weighted by DGCA passenger-traffic share (see
basket.py), matching the PS's requirement for a "PSD given routes and
weights" index.

    APIx(t) = 100 * sum_r [ w_r * ( P_r(t) / P_r(base) ) ]

Where for each route r:
  - P_r(t)    = today's representative fare (median across AP windows,
                itself weighted toward the T+15/T+30 windows since those
                carry the bulk of real bookings, per DGCA booking-curve data)
  - P_r(base) = the fare for that route on the index base date
  - w_r       = the route's fixed basket weight

The AP-window blend uses weights that favour typical booking lead times
over last-minute/rack fares, so a single last-minute price spike on one
route doesn't dominate the whole index.
"""
from datetime import date, timedelta
from sqlalchemy.orm import Session

from .basket import ROUTE_BASKET, ADVANCE_PURCHASE_WINDOWS
from .models import DailyRouteFare, APIxIndexValue

# Booking-curve weights across AP windows (T+1 ... T+45): most Indian
# domestic leisure/business bookings cluster around 7-30 days out.
_AP_BLEND_WEIGHTS = {1: 0.10, 7: 0.30, 15: 0.30, 30: 0.22, 45: 0.08}


def _route_representative_fare(db: Session, route_code: str, index_date: date) -> float | None:
    rows = (
        db.query(DailyRouteFare)
        .filter(DailyRouteFare.route_code == route_code)
        .filter(DailyRouteFare.index_date == index_date)
        .all()
    )
    if not rows:
        return None
    by_ap = {r.advance_purchase_days: r.median_fare for r in rows}
    total_w, total_v = 0.0, 0.0
    for ap, w in _AP_BLEND_WEIGHTS.items():
        if ap in by_ap:
            total_v += by_ap[ap] * w
            total_w += w
    if total_w == 0:
        return None
    return total_v / total_w


def compute_index(db: Session, index_date: date, base_date: date) -> APIxIndexValue | None:
    base_fares = {r["code"]: _route_representative_fare(db, r["code"], base_date) for r in ROUTE_BASKET}
    today_fares = {r["code"]: _route_representative_fare(db, r["code"], index_date) for r in ROUTE_BASKET}

    weighted_sum, weight_covered, routes_covered = 0.0, 0.0, 0
    for route in ROUTE_BASKET:
        code, w = route["code"], route["weight"]
        base_p, today_p = base_fares.get(code), today_fares.get(code)
        if base_p and today_p and base_p > 0:
            weighted_sum += w * (today_p / base_p)
            weight_covered += w
            routes_covered += 1

    if weight_covered == 0:
        return None

    apix_value = round(100 * (weighted_sum / weight_covered), 3)

    prev_day = db.query(APIxIndexValue).filter(
        APIxIndexValue.index_date == index_date - timedelta(days=1)
    ).first()
    prev_month = db.query(APIxIndexValue).filter(
        APIxIndexValue.index_date == index_date - timedelta(days=30)
    ).first()

    pct_dod = round(((apix_value / prev_day.apix_value) - 1) * 100, 3) if prev_day else 0.0
    pct_mom = round(((apix_value / prev_month.apix_value) - 1) * 100, 3) if prev_month else 0.0

    total_quotes = (
        db.query(DailyRouteFare)
        .filter(DailyRouteFare.index_date == index_date)
        .count()
    )

    existing = db.query(APIxIndexValue).filter(APIxIndexValue.index_date == index_date).first()
    if existing:
        existing.apix_value = apix_value
        existing.pct_change_dod = pct_dod
        existing.pct_change_mom = pct_mom
        existing.routes_covered = routes_covered
        existing.total_quotes_used = total_quotes
        db.commit()
        return existing

    row = APIxIndexValue(
        index_date=index_date, frequency="daily", apix_value=apix_value,
        pct_change_dod=pct_dod, pct_change_mom=pct_mom,
        routes_covered=routes_covered, total_quotes_used=total_quotes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
