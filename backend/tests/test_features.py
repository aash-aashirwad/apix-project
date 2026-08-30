from datetime import date, timedelta
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, DailyRouteFare
from app.recommender import recommend_booking_window, _trailing_average
from app.alerts import scan_for_alerts, SURGE_THRESHOLD_PCT, DROP_THRESHOLD_PCT
from app.cpi_simulator import simulate_cpi_contribution, CPI_TRANSPORT_WEIGHT_PCT
from app.basket import ROUTE_BASKET


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def _add_fare(db, route_code, index_date, ap, fare, sample_size=10):
    db.add(DailyRouteFare(
        route_code=route_code, index_date=index_date, advance_purchase_days=ap,
        median_fare=fare, min_fare=fare * 0.9, max_fare=fare * 1.1,
        sample_size=sample_size, carrier_breakdown="{}",
    ))


# --- Recommender ---------------------------------------------------------

def test_recommender_flags_high_confidence_when_below_trailing_avg(db_session):
    route = "DEL-BOM"
    today = date(2026, 8, 20)
    # 30 days of trailing history at 5000
    for i in range(1, 31):
        _add_fare(db_session, route, today - timedelta(days=i), 15, 5000.0)
    # Today's fare at T+15 is well below trailing avg
    _add_fare(db_session, route, today, 15, 4200.0)
    db_session.commit()

    result = recommend_booking_window(db_session, route, today)
    assert result["recommended_window"] == 15
    assert result["confidence"] == "high"
    assert result["recommended_fare"] == 4200.0


def test_recommender_low_confidence_when_no_trailing_history(db_session):
    route = "DEL-BOM"
    today = date(2026, 8, 20)
    _add_fare(db_session, route, today, 30, 4700.0)
    db_session.commit()

    result = recommend_booking_window(db_session, route, today)
    assert result["recommended_window"] == 30
    assert result["confidence"] == "low"


def test_recommender_no_data_returns_none(db_session):
    result = recommend_booking_window(db_session, "XXX-YYY", date(2026, 8, 20))
    assert result["recommendation"] is None


def test_trailing_average_excludes_target_date(db_session):
    route = "DEL-BOM"
    target = date(2026, 8, 20)
    for i in range(1, 6):
        _add_fare(db_session, route, target - timedelta(days=i), 15, 5000.0)
    _add_fare(db_session, route, target, 15, 99999.0)  # should be excluded
    db_session.commit()

    avg = _trailing_average(db_session, route, 15, target, window_days=30)
    assert avg == 5000.0


# --- Alerts ---------------------------------------------------------------

def test_alerts_detect_surge(db_session):
    route = ROUTE_BASKET[0]["code"]
    today = date(2026, 8, 20)
    yesterday = today - timedelta(days=1)
    for ap in [1, 7, 15, 30, 45]:
        _add_fare(db_session, route, yesterday, ap, 5000.0)
        _add_fare(db_session, route, today, ap, 6000.0)  # +20%, above threshold
    db_session.commit()

    alerts = scan_for_alerts(db_session, today)
    matching = [a for a in alerts if a.route_code == route]
    assert len(matching) == 1
    assert matching[0].alert_type == "surge"
    assert matching[0].pct_change >= SURGE_THRESHOLD_PCT


def test_alerts_detect_drop(db_session):
    route = ROUTE_BASKET[0]["code"]
    today = date(2026, 8, 20)
    yesterday = today - timedelta(days=1)
    for ap in [1, 7, 15, 30, 45]:
        _add_fare(db_session, route, yesterday, ap, 5000.0)
        _add_fare(db_session, route, today, ap, 4200.0)  # -16%, below threshold
    db_session.commit()

    alerts = scan_for_alerts(db_session, today)
    matching = [a for a in alerts if a.route_code == route]
    assert len(matching) == 1
    assert matching[0].alert_type == "drop"


def test_alerts_no_alert_for_small_moves(db_session):
    route = ROUTE_BASKET[0]["code"]
    today = date(2026, 8, 20)
    yesterday = today - timedelta(days=1)
    for ap in [1, 7, 15, 30, 45]:
        _add_fare(db_session, route, yesterday, ap, 5000.0)
        _add_fare(db_session, route, today, ap, 5100.0)  # +2%, well within normal range
    db_session.commit()

    alerts = scan_for_alerts(db_session, today)
    matching = [a for a in alerts if a.route_code == route]
    assert len(matching) == 0


def test_alerts_sorted_by_magnitude(db_session):
    today = date(2026, 8, 20)
    yesterday = today - timedelta(days=1)
    routes = [r["code"] for r in ROUTE_BASKET[:2]]
    moves = [5000.0 * 1.15, 5000.0 * 1.30]  # +15% and +30%
    for route, new_fare in zip(routes, moves):
        for ap in [1, 7, 15, 30, 45]:
            _add_fare(db_session, route, yesterday, ap, 5000.0)
            _add_fare(db_session, route, today, ap, new_fare)
    db_session.commit()

    alerts = scan_for_alerts(db_session, today)
    assert len(alerts) == 2
    assert abs(alerts[0].pct_change) >= abs(alerts[1].pct_change)


# --- CPI Simulator ----------------------------------------------------------

def test_cpi_simulator_zero_change_gives_zero_contribution():
    result = simulate_cpi_contribution(apix_pct_change=0.0)
    assert result["implied_overall_cpi_contribution_pct_points"] == 0.0


def test_cpi_simulator_uses_real_transport_weight():
    result = simulate_cpi_contribution(apix_pct_change=10.0)
    assert result["transport_subgroup_weight_pct"] == CPI_TRANSPORT_WEIGHT_PCT


def test_cpi_simulator_scales_with_air_travel_share():
    low_share = simulate_cpi_contribution(apix_pct_change=10.0, air_travel_share_of_subgroup_pct=4.0)
    high_share = simulate_cpi_contribution(apix_pct_change=10.0, air_travel_share_of_subgroup_pct=16.0)
    assert high_share["implied_overall_cpi_contribution_pct_points"] > low_share["implied_overall_cpi_contribution_pct_points"]


def test_cpi_simulator_negative_change_gives_negative_contribution():
    result = simulate_cpi_contribution(apix_pct_change=-5.0)
    assert result["implied_overall_cpi_contribution_pct_points"] < 0
