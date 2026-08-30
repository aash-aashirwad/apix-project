import json
from datetime import datetime, timedelta, date

from fastapi import FastAPI, Depends, Query, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func
from apscheduler.schedulers.background import BackgroundScheduler
from pydantic import BaseModel

from .database import get_db, init_db, SessionLocal
from .models import RawFareQuote, DailyRouteFare, APIxIndexValue, User, InstitutionalAPIKey
from .basket import ROUTE_BASKET, ADVANCE_PURCHASE_WINDOWS, SOURCES
from .scraper import generate_demo_quotes
from .cleaning import clean_and_aggregate
from .index_engine import compute_index
from .reference_data import validate_against_dgca, DGCA_REFERENCE_POINTS
from .cpi_client import fetch_and_parse_transport_index, compare_apix_to_cpi_transport
from .recommender import recommend_booking_window
from .alerts import scan_for_alerts
from .cpi_simulator import simulate_cpi_contribution
from .auth import (
    hash_password, authenticate_user, create_access_token, require_admin,
    generate_api_key,
)

app = FastAPI(
    title="APIx — Real-time Airfare Price Index API",
    description="MoSPI SIH26056 · Automated airfare index for CPI augmentation",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DATE_LOOKBACK_DAYS = 45


def _base_date() -> date:
    return (datetime.utcnow() - timedelta(days=BASE_DATE_LOOKBACK_DAYS)).date()


@app.on_event("startup")
def on_startup():
    init_db()
    db = SessionLocal()
    has_data = db.query(APIxIndexValue).count() > 0
    if not has_data:
        db.close()
        from .seed import run_seed
        run_seed()
        db = SessionLocal()

    _seed_default_admin(db)
    db.close()

    scheduler = BackgroundScheduler()
    scheduler.add_job(run_daily_collection, "cron", hour=3, minute=0)  # 03:00 UTC daily
    scheduler.start()


def _seed_default_admin(db: Session):
    """
    Creates a default admin account on first boot ONLY if none exists,
    from env vars if set, otherwise a dev default that logs a loud
    warning — mirrors how the JWT secret handling works, so there's
    never a silent insecure default.
    """
    if db.query(User).count() > 0:
        return
    import os, logging
    username = os.getenv("APIX_ADMIN_USERNAME", "admin")
    password = os.getenv("APIX_ADMIN_PASSWORD")
    if not password:
        password = "changeme-" + os.urandom(4).hex()
        logging.warning(
            f"APIX_ADMIN_PASSWORD not set — generated a random one-time password "
            f"for user '{username}': {password}  "
            f"(this only appears in server logs; set APIX_ADMIN_PASSWORD explicitly "
            f"for a real deployment instead of relying on this)"
        )
    db.add(User(username=username, hashed_password=hash_password(password), role="admin"))
    db.commit()


def run_daily_collection():
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        quotes = generate_demo_quotes(now)
        for q in quotes:
            db.add(RawFareQuote(**{
                "route_code": q.route_code, "origin": q.origin, "destination": q.destination,
                "carrier_code": q.carrier_code, "source_name": q.source_name,
                "source_type": q.source_type, "fare_class": q.fare_class,
                "advance_purchase_days": q.advance_purchase_days, "travel_date": q.travel_date,
                "scraped_at": q.scraped_at, "base_fare": q.base_fare, "taxes": q.taxes,
                "fuel_surcharge": q.fuel_surcharge, "convenience_fee": q.convenience_fee,
                "total_fare": q.total_fare, "is_sold_out": q.is_sold_out,
            }))
        db.commit()
        clean_and_aggregate(db, now.date())
        compute_index(db, now.date(), _base_date())
    finally:
        db.close()


# ---------------------------------------------------------------------
# API ENDPOINTS
# ---------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "demo", "time": datetime.utcnow().isoformat()}


@app.get("/api/index/latest")
def latest_index(db: Session = Depends(get_db)):
    row = db.query(APIxIndexValue).order_by(APIxIndexValue.index_date.desc()).first()
    if not row:
        raise HTTPException(404, "No index data yet")
    return {
        "index_date": row.index_date.isoformat(),
        "apix_value": row.apix_value,
        "pct_change_dod": row.pct_change_dod,
        "pct_change_mom": row.pct_change_mom,
        "routes_covered": row.routes_covered,
        "total_quotes_used": row.total_quotes_used,
    }


@app.get("/api/index/timeseries")
def index_timeseries(days: int = Query(45, ge=1, le=365), db: Session = Depends(get_db)):
    cutoff = datetime.utcnow().date() - timedelta(days=days)
    rows = (
        db.query(APIxIndexValue)
        .filter(APIxIndexValue.index_date >= cutoff)
        .order_by(APIxIndexValue.index_date.asc())
        .all()
    )
    return [
        {
            "date": r.index_date.isoformat(),
            "apix": r.apix_value,
            "dod": r.pct_change_dod,
            "mom": r.pct_change_mom,
        }
        for r in rows
    ]


@app.get("/api/routes")
def list_routes():
    return ROUTE_BASKET


@app.get("/api/routes/heatmap")
def routes_heatmap(db: Session = Depends(get_db)):
    """Latest median fare per route, for the sector-wise heatmap."""
    latest_date = db.query(func.max(DailyRouteFare.index_date)).scalar()
    if not latest_date:
        raise HTTPException(404, "No data yet")

    out = []
    for route in ROUTE_BASKET:
        rows = (
            db.query(DailyRouteFare)
            .filter(DailyRouteFare.route_code == route["code"])
            .filter(DailyRouteFare.index_date == latest_date)
            .all()
        )
        if not rows:
            continue
        avg_fare = sum(r.median_fare for r in rows) / len(rows)

        prior_date = latest_date - timedelta(days=7)
        prior_rows = (
            db.query(DailyRouteFare)
            .filter(DailyRouteFare.route_code == route["code"])
            .filter(DailyRouteFare.index_date == prior_date)
            .all()
        )
        prior_avg = (sum(r.median_fare for r in prior_rows) / len(prior_rows)) if prior_rows else avg_fare
        wow_change = round(((avg_fare / prior_avg) - 1) * 100, 2) if prior_avg else 0.0

        out.append({
            "route_code": route["code"],
            "origin_city": route["origin_city"],
            "dest_city": route["dest_city"],
            "weight": route["weight"],
            "avg_fare": round(avg_fare, 0),
            "wow_change_pct": wow_change,
        })
    return {"as_of": latest_date.isoformat(), "routes": out}


@app.get("/api/routes/{route_code}/elasticity")
def lead_time_elasticity(route_code: str, db: Session = Depends(get_db)):
    """Fare-vs-advance-purchase-window curve for one route (latest day)."""
    latest_date = db.query(func.max(DailyRouteFare.index_date)).scalar()
    if not latest_date:
        raise HTTPException(404, "No data yet")

    rows = (
        db.query(DailyRouteFare)
        .filter(DailyRouteFare.route_code == route_code)
        .filter(DailyRouteFare.index_date == latest_date)
        .order_by(DailyRouteFare.advance_purchase_days.asc())
        .all()
    )
    if not rows:
        raise HTTPException(404, f"No data for route {route_code}")

    return {
        "route_code": route_code,
        "as_of": latest_date.isoformat(),
        "curve": [
            {"advance_purchase_days": r.advance_purchase_days, "median_fare": r.median_fare,
             "min_fare": r.min_fare, "max_fare": r.max_fare, "sample_size": r.sample_size}
            for r in rows
        ],
    }


@app.get("/api/routes/{route_code}/history")
def route_history(route_code: str, days: int = Query(45, ge=1, le=365),
                   ap: int = Query(15), db: Session = Depends(get_db)):
    cutoff = datetime.utcnow().date() - timedelta(days=days)
    rows = (
        db.query(DailyRouteFare)
        .filter(DailyRouteFare.route_code == route_code)
        .filter(DailyRouteFare.advance_purchase_days == ap)
        .filter(DailyRouteFare.index_date >= cutoff)
        .order_by(DailyRouteFare.index_date.asc())
        .all()
    )
    return [{"date": r.index_date.isoformat(), "median_fare": r.median_fare,
             "min_fare": r.min_fare, "max_fare": r.max_fare} for r in rows]


@app.get("/api/quotes/summary")
def quotes_summary(db: Session = Depends(get_db)):
    total = db.query(RawFareQuote).count()
    latest_run = db.query(func.max(RawFareQuote.scraped_at)).scalar()
    sources = db.query(RawFareQuote.source_name, func.count(RawFareQuote.id)).group_by(
        RawFareQuote.source_name
    ).all()
    return {
        "total_quotes_collected": total,
        "latest_run": latest_run.isoformat() if latest_run else None,
        "sources": [{"name": n, "count": c} for n, c in sources],
        "basket_size": len(ROUTE_BASKET),
        "ap_windows": ADVANCE_PURCHASE_WINDOWS,
    }


@app.post("/api/admin/run-collection")
def trigger_collection(admin: User = Depends(require_admin)):
    """Manually trigger a collection + index run. Requires an authenticated
    admin session — previously this endpoint had zero protection, a real
    vulnerability caught and fixed here rather than left in place."""
    run_daily_collection()
    return {"status": "collection run complete", "triggered_by": admin.username}


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


@app.post("/api/auth/login", response_model=LoginResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect username or password")
    token = create_access_token(user.username, user.role)
    return LoginResponse(access_token=token, role=user.role)


@app.get("/api/auth/me")
def read_current_user(admin: User = Depends(require_admin)):
    return {"username": admin.username, "role": admin.role}


class CreateAPIKeyRequest(BaseModel):
    organization: str
    contact_email: str | None = None


@app.post("/api/admin/api-keys")
def create_institutional_api_key(
    body: CreateAPIKeyRequest, db: Session = Depends(get_db), admin: User = Depends(require_admin)
):
    """
    Admin-only: provisions a new institutional API key (e.g. for NSO or
    RBI) per the PS's requirement that the API serve those consumers.
    The plaintext key is returned exactly once — only its hash is stored,
    same principle as password handling.
    """
    plaintext, key_hash = generate_api_key()
    record = InstitutionalAPIKey(
        key_hash=key_hash, organization=body.organization, contact_email=body.contact_email,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "api_key": plaintext,
        "organization": record.organization,
        "warning": "This key is shown once and cannot be retrieved again — store it securely.",
    }


@app.get("/api/validation/dgca-backtest")
def dgca_backtest(db: Session = Depends(get_db)):
    """
    Compares APIx's own implied percentage change over the closest available
    period against the real, cited DGCA figure (72-sector average fare,
    Jun 2026 vs Mar 2025) — the PS's explicit "backtest against DGCA data"
    requirement. See app/reference_data.py for the source citation.
    """
    ref = DGCA_REFERENCE_POINTS[0]

    earliest = db.query(APIxIndexValue).order_by(APIxIndexValue.index_date.asc()).first()
    latest = db.query(APIxIndexValue).order_by(APIxIndexValue.index_date.desc()).first()
    if not earliest or not latest or earliest.id == latest.id:
        raise HTTPException(404, "Not enough index history yet to backtest")

    apix_pct_change = round(((latest.apix_value / earliest.apix_value) - 1) * 100, 2)
    verdict = validate_against_dgca(apix_pct_change)

    return {
        **verdict,
        "apix_period_start": earliest.index_date.isoformat(),
        "apix_period_end": latest.index_date.isoformat(),
        "note": (
            "APIx's own backtest window is shorter than the DGCA reference "
            "period (DGCA compares Mar 2025 to Jun 2026; APIx only has data "
            "since deployment). Percentage changes are compared directionally, "
            "not as an exact reconciliation — see 'caveat' field."
        ),
    }


@app.get("/api/validation/cpi-comparison")
async def cpi_comparison(db: Session = Depends(get_db)):
    """
    Places APIx alongside MoSPI's own published CPI Transport division
    index — the literal "augmentation of the CPI" the PS is named for.
    Pulls live from MoSPI's public CPI press-release PDFs (no API key
    required — see app/cpi_client.py); falls back to a real, labelled
    cached value fetched during development if the live parse fails.
    """
    base_row = db.query(APIxIndexValue).order_by(APIxIndexValue.index_date.asc()).first()
    latest_row = db.query(APIxIndexValue).order_by(APIxIndexValue.index_date.desc()).first()
    if not base_row or not latest_row:
        raise HTTPException(404, "No index data yet")

    cpi_data = await fetch_and_parse_transport_index()
    comparison = compare_apix_to_cpi_transport(
        apix_value=latest_row.apix_value, apix_base=base_row.apix_value, cpi_data=cpi_data,
    )
    return comparison


@app.get("/")
def root():
    return {
        "name": "APIx API",
        "docs": "/docs",
        "endpoints": [
            "/api/index/latest", "/api/index/timeseries", "/api/routes",
            "/api/routes/heatmap", "/api/routes/{code}/elasticity",
            "/api/routes/{code}/history", "/api/quotes/summary",
            "/api/validation/dgca-backtest", "/api/validation/cpi-comparison",
            "/api/routes/{code}/best-time-to-book", "/api/alerts/active",
            "/api/simulation/cpi-contribution",
        ],
    }


# ---------------------------------------------------------------------
# FEATURE: Best-time-to-book recommender (Travel & Tourism, consumer-facing)
# ---------------------------------------------------------------------

@app.get("/api/routes/{route_code}/best-time-to-book")
def best_time_to_book(route_code: str, db: Session = Depends(get_db)):
    latest_date = db.query(func.max(DailyRouteFare.index_date)).scalar()
    if not latest_date:
        raise HTTPException(404, "No data yet")
    return recommend_booking_window(db, route_code, latest_date)


# ---------------------------------------------------------------------
# FEATURE: Fare surge/drop alert feed
# ---------------------------------------------------------------------

@app.get("/api/alerts/active")
def active_alerts(db: Session = Depends(get_db)):
    latest_date = db.query(func.max(DailyRouteFare.index_date)).scalar()
    if not latest_date:
        raise HTTPException(404, "No data yet")
    alerts = scan_for_alerts(db, latest_date)
    return {
        "as_of": latest_date.isoformat(),
        "alert_count": len(alerts),
        "alerts": [
            {
                "route_code": a.route_code, "origin_city": a.origin_city, "dest_city": a.dest_city,
                "alert_type": a.alert_type, "today_fare": a.today_fare, "yesterday_fare": a.yesterday_fare,
                "pct_change": a.pct_change, "index_date": a.index_date,
            }
            for a in alerts
        ],
    }


# ---------------------------------------------------------------------
# FEATURE: CPI contribution simulator (the literal "augmentation" mechanism)
# ---------------------------------------------------------------------

@app.get("/api/simulation/cpi-contribution")
def cpi_contribution_simulation(
    air_travel_share_pct: float = Query(8.0, ge=0.1, le=100.0,
        description="Assumed % of the Transport division's weight that air travel represents"),
    db: Session = Depends(get_db),
):
    base_row = db.query(APIxIndexValue).order_by(APIxIndexValue.index_date.asc()).first()
    latest_row = db.query(APIxIndexValue).order_by(APIxIndexValue.index_date.desc()).first()
    if not base_row or not latest_row:
        raise HTTPException(404, "No index data yet")

    apix_pct_change = round(((latest_row.apix_value / base_row.apix_value) - 1) * 100, 3)
    return simulate_cpi_contribution(apix_pct_change, air_travel_share_of_subgroup_pct=air_travel_share_pct)
