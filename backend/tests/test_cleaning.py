from datetime import date, datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, RawFareQuote
from app.cleaning import clean_and_aggregate, _iqr_bounds


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def _make_quote(**overrides):
    defaults = dict(
        route_code="DEL-BOM", origin="DEL", destination="BOM", carrier_code="6E",
        source_name="IndiGo Direct", source_type="airline", fare_class="economy",
        advance_purchase_days=15, travel_date=date(2026, 9, 1),
        scraped_at=datetime(2026, 8, 17, 3, 0), base_fare=4000.0, taxes=560.0,
        fuel_surcharge=200.0, convenience_fee=0.0, total_fare=4760.0, is_sold_out=False,
    )
    defaults.update(overrides)
    return RawFareQuote(**defaults)


def test_iqr_bounds_small_sample_returns_unbounded():
    lower, upper = _iqr_bounds([100.0, 200.0])
    assert lower == float("-inf")
    assert upper == float("inf")


def test_iqr_bounds_flags_extreme_outlier():
    values = [4000, 4100, 4050, 3950, 4200, 40000]  # last one is a wild outlier
    lower, upper = _iqr_bounds(values)
    assert 40000 > upper


def test_clean_and_aggregate_excludes_sold_out(db_session):
    db_session.add(_make_quote(total_fare=4760.0, is_sold_out=False))
    db_session.add(_make_quote(total_fare=99999.0, is_sold_out=True))
    db_session.commit()

    written = clean_and_aggregate(db_session, date(2026, 8, 17))
    assert written == 1


def test_clean_and_aggregate_flags_outliers(db_session):
    # 5 normal quotes + 1 extreme outlier in the same route/AP group
    for fare in [4700, 4750, 4800, 4720, 4680]:
        db_session.add(_make_quote(total_fare=float(fare)))
    db_session.add(_make_quote(total_fare=50000.0))  # outlier
    db_session.commit()

    clean_and_aggregate(db_session, date(2026, 8, 17))

    from app.models import DailyRouteFare
    row = db_session.query(DailyRouteFare).filter_by(route_code="DEL-BOM", advance_purchase_days=15).first()
    assert row is not None
    # Median of the 5 normal fares should not be dragged by the outlier
    assert row.median_fare < 10000
    assert row.sample_size == 5  # outlier excluded from the aggregate


def test_clean_and_aggregate_no_valid_quotes_writes_nothing(db_session):
    db_session.add(_make_quote(is_sold_out=True))
    db_session.commit()
    written = clean_and_aggregate(db_session, date(2026, 8, 17))
    assert written == 0
