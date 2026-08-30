from datetime import date
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, DailyRouteFare
from app.index_engine import compute_index, _route_representative_fare
from app.basket import ROUTE_BASKET


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def _seed_flat_fares(db, index_date, fare=5000.0):
    """Every route, every AP window, same fare -> index should equal exactly 100."""
    for route in ROUTE_BASKET:
        for ap in [1, 7, 15, 30, 45]:
            db.add(DailyRouteFare(
                route_code=route["code"], index_date=index_date, advance_purchase_days=ap,
                median_fare=fare, min_fare=fare * 0.9, max_fare=fare * 1.1,
                sample_size=10, carrier_breakdown="{}",
            ))
    db.commit()


def test_index_equals_100_when_fares_unchanged(db_session):
    base_date = date(2026, 7, 1)
    today = date(2026, 8, 17)
    _seed_flat_fares(db_session, base_date, fare=5000.0)
    _seed_flat_fares(db_session, today, fare=5000.0)

    result = compute_index(db_session, today, base_date)
    assert result is not None
    assert abs(result.apix_value - 100.0) < 0.01


def test_index_reflects_uniform_price_increase(db_session):
    base_date = date(2026, 7, 1)
    today = date(2026, 8, 17)
    _seed_flat_fares(db_session, base_date, fare=5000.0)
    _seed_flat_fares(db_session, today, fare=5500.0)  # +10% across the board

    result = compute_index(db_session, today, base_date)
    assert abs(result.apix_value - 110.0) < 0.5


def test_index_returns_none_with_no_data(db_session):
    result = compute_index(db_session, date(2026, 8, 17), date(2026, 7, 1))
    assert result is None


def test_route_representative_fare_blends_ap_windows(db_session):
    idx_date = date(2026, 8, 17)
    for ap, fare in [(1, 14000), (7, 7800), (15, 5700), (30, 4700), (45, 3900)]:
        db_session.add(DailyRouteFare(
            route_code="DEL-BOM", index_date=idx_date, advance_purchase_days=ap,
            median_fare=fare, min_fare=fare, max_fare=fare, sample_size=5, carrier_breakdown="{}",
        ))
    db_session.commit()

    rep_fare = _route_representative_fare(db_session, "DEL-BOM", idx_date)
    # Manually verified expected value: weighted avg with _AP_BLEND_WEIGHTS
    # {1:.10, 7:.30, 15:.30, 30:.22, 45:.08} over (14000,7800,5700,4700,3900)
    # = 1400+2340+1710+1034+312 = 6796.
    expected = 14000*0.10 + 7800*0.30 + 5700*0.30 + 4700*0.22 + 3900*0.08
    assert abs(rep_fare - expected) < 0.01
    # And it should sit strictly between the T+1 spike and the T+45 floor,
    # skewed toward the T+7/T+15 core where most bookings happen.
    assert 3900 < rep_fare < 14000


def test_route_representative_fare_missing_route_returns_none(db_session):
    result = _route_representative_fare(db_session, "XXX-YYY", date(2026, 8, 17))
    assert result is None
