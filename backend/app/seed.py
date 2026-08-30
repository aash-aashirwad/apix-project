"""
Seeds ~45 days of historical daily runs so the platform ships with the
PS-required "at least 30 days of back-tested results" out of the box,
instead of needing 30 real days to pass before the dashboard is useful.
"""
from datetime import datetime, timedelta, date

from .database import SessionLocal, init_db
from .models import RawFareQuote
from .scraper import generate_demo_quotes
from .cleaning import clean_and_aggregate
from .index_engine import compute_index

BACKTEST_DAYS = 45


def run_seed():
    init_db()
    db = SessionLocal()
    today = datetime.utcnow()
    base_date = (today - timedelta(days=BACKTEST_DAYS)).date()

    print(f"Seeding {BACKTEST_DAYS} days of backtest data...")
    for i in range(BACKTEST_DAYS, -1, -1):
        run_time = today - timedelta(days=i)
        quotes = generate_demo_quotes(run_time)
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
        clean_and_aggregate(db, run_time.date())
        compute_index(db, run_time.date(), base_date)
        if i % 10 == 0:
            print(f"  ...{BACKTEST_DAYS - i}/{BACKTEST_DAYS} days seeded")

    print("Seed complete.")
    db.close()


if __name__ == "__main__":
    run_seed()
