"""
Fare Surge Alert Engine
--------------------------
Directly reuses the PS's own stated pain point — "airfares... vary by
200-400% within a single day" — and turns it into a monitoring feature:
flag routes where today's fare has moved sharply against the route's own
recent baseline, at daily-index-update frequency. This is the kind of
signal NSO/RBI would actually want surfaced automatically rather than
having to eyeball a chart, and it's a natural fit for Travel & Tourism as
a consumer-facing "fares are unusually high on this route right now" feed.

Surge is measured per route (not per route+AP-window) using the same
booking-curve-blended representative fare the index engine itself uses,
so an alert firing is directly traceable to the same number the APIx
value is built from — no separate, unexplainable metric.
"""
from datetime import date, timedelta
from dataclasses import dataclass

from sqlalchemy.orm import Session
from .basket import ROUTE_BASKET
from .index_engine import _route_representative_fare

SURGE_THRESHOLD_PCT = 12.0   # representative fare up >12% day-over-day
DROP_THRESHOLD_PCT = -12.0   # or down >12% -> also worth flagging (fare drop alert)


@dataclass
class FareAlert:
    route_code: str
    origin_city: str
    dest_city: str
    alert_type: str          # "surge" | "drop"
    today_fare: float
    yesterday_fare: float
    pct_change: float
    index_date: str


def scan_for_alerts(db: Session, as_of: date) -> list[FareAlert]:
    yesterday = as_of - timedelta(days=1)
    alerts: list[FareAlert] = []

    for route in ROUTE_BASKET:
        code = route["code"]
        today_fare = _route_representative_fare(db, code, as_of)
        prev_fare = _route_representative_fare(db, code, yesterday)
        if not today_fare or not prev_fare:
            continue

        pct_change = round(((today_fare / prev_fare) - 1) * 100, 2)

        if pct_change >= SURGE_THRESHOLD_PCT:
            alert_type = "surge"
        elif pct_change <= DROP_THRESHOLD_PCT:
            alert_type = "drop"
        else:
            continue

        alerts.append(FareAlert(
            route_code=code, origin_city=route["origin_city"], dest_city=route["dest_city"],
            alert_type=alert_type, today_fare=round(today_fare, 2), yesterday_fare=round(prev_fare, 2),
            pct_change=pct_change, index_date=as_of.isoformat(),
        ))

    # Largest moves first, surges before drops of similar magnitude
    alerts.sort(key=lambda a: abs(a.pct_change), reverse=True)
    return alerts
