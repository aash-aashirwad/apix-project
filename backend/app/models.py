from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, Float, String, Date, DateTime, ForeignKey, Index, Boolean
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class RawFareQuote(Base):
    """Every quote as scraped, before cleaning. Nothing is discarded here."""
    __tablename__ = "raw_fare_quotes"

    id = Column(Integer, primary_key=True)
    route_code = Column(String(16), index=True, nullable=False)
    origin = Column(String(4), nullable=False)
    destination = Column(String(4), nullable=False)
    carrier_code = Column(String(4), nullable=False)
    source_name = Column(String(64), nullable=False)      # airline site or OTA name
    source_type = Column(String(16), nullable=False)      # 'airline' | 'ota'
    fare_class = Column(String(16), default="economy")
    advance_purchase_days = Column(Integer, nullable=False)   # T+n
    travel_date = Column(Date, nullable=False)
    scraped_at = Column(DateTime, default=datetime.utcnow, index=True)

    base_fare = Column(Float, nullable=False)
    taxes = Column(Float, default=0.0)
    fuel_surcharge = Column(Float, default=0.0)
    convenience_fee = Column(Float, default=0.0)
    total_fare = Column(Float, nullable=False)

    is_sold_out = Column(Boolean, default=False)
    is_outlier = Column(Boolean, default=False)   # flagged by cleaning pipeline
    is_valid = Column(Boolean, default=True)       # False = excluded from index

    __table_args__ = (
        Index("ix_route_date_scraped", "route_code", "travel_date", "scraped_at"),
    )


class DailyRouteFare(Base):
    """Cleaned, aggregated (median) fare per route per AP-window per day."""
    __tablename__ = "daily_route_fares"

    id = Column(Integer, primary_key=True)
    route_code = Column(String(16), index=True, nullable=False)
    index_date = Column(Date, index=True, nullable=False)   # date the index refers to
    advance_purchase_days = Column(Integer, nullable=False)
    median_fare = Column(Float, nullable=False)
    min_fare = Column(Float, nullable=False)
    max_fare = Column(Float, nullable=False)
    sample_size = Column(Integer, nullable=False)
    carrier_breakdown = Column(String(512), default="{}")   # JSON string

    __table_args__ = (
        Index("ix_route_indexdate_ap", "route_code", "index_date", "advance_purchase_days"),
    )


class APIxIndexValue(Base):
    """The published Airfare Price Index value, daily/weekly/monthly."""
    __tablename__ = "apix_index_values"

    id = Column(Integer, primary_key=True)
    index_date = Column(Date, index=True, nullable=False, unique=True)
    frequency = Column(String(8), default="daily")   # daily | weekly | monthly
    apix_value = Column(Float, nullable=False)        # base period = 100
    pct_change_dod = Column(Float, default=0.0)       # day over day
    pct_change_mom = Column(Float, default=0.0)       # month over month
    pct_change_yoy = Column(Float, default=None, nullable=True)
    routes_covered = Column(Integer, default=0)
    total_quotes_used = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    """Admin/operator accounts — protects write/admin endpoints
    (e.g. manually triggering a collection run) with real auth
    instead of leaving them open to anyone who finds the URL."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    hashed_password = Column(String(128), nullable=False)
    role = Column(String(16), default="admin")   # admin | operator
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class InstitutionalAPIKey(Base):
    """
    Per the PS's own requirement — "an API that the NSO and RBI can
    consume" — institutional consumers get provisioned API keys rather
    than sharing one admin login. Keys are scoped to read-only data
    endpoints (never admin/write endpoints) and tracked for usage, which
    is what a real government data-consumption API needs for audit.
    """
    __tablename__ = "institutional_api_keys"

    id = Column(Integer, primary_key=True)
    key_hash = Column(String(128), unique=True, nullable=False, index=True)
    organization = Column(String(128), nullable=False)   # e.g. "NSO", "RBI - DEPR"
    contact_email = Column(String(128), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)
    request_count = Column(Integer, default=0)
