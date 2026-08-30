import pytest
from datetime import date, datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import User, DailyRouteFare, APIxIndexValue, RawFareQuote
from app.auth import hash_password, create_access_token
from app.basket import ROUTE_BASKET


# Create in-memory SQLite engine for API testing with StaticPool
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Create admin user
    db.add(User(username="admin", hashed_password=hash_password("adminpass123"), role="admin"))

    # Add sample daily route fares & index values
    today = date(2026, 8, 20)
    yesterday = today - timedelta(days=1)
    base_date = today - timedelta(days=45)

    for d in [base_date, yesterday, today]:
        for r in ROUTE_BASKET:
            for ap in [1, 7, 15, 30, 45]:
                db.add(DailyRouteFare(
                    route_code=r["code"],
                    index_date=d,
                    advance_purchase_days=ap,
                    median_fare=5000.0 if d != today else 5500.0,
                    min_fare=4500.0,
                    max_fare=6000.0,
                    sample_size=10,
                    carrier_breakdown="{\"6E\": 5, \"AI\": 5}",
                ))

        # Add index values
        db.add(APIxIndexValue(
            index_date=d,
            frequency="daily",
            apix_value=100.0 if d == base_date else (105.0 if d == yesterday else 110.0),
            pct_change_dod=4.76 if d == today else 0.0,
            pct_change_mom=10.0 if d == today else 0.0,
            routes_covered=len(ROUTE_BASKET),
            total_quotes_used=len(ROUTE_BASKET) * 5 * 10,
        ))

    # Add a sample raw fare quote
    db.add(RawFareQuote(
        route_code="DEL-BOM",
        origin="DEL",
        destination="BOM",
        carrier_code="6E",
        source_name="IndiGo Direct",
        source_type="airline",
        fare_class="economy",
        advance_purchase_days=15,
        travel_date=today + timedelta(days=15),
        scraped_at=datetime.utcnow(),
        base_fare=4000.0,
        taxes=560.0,
        fuel_surcharge=200.0,
        convenience_fee=0.0,
        total_fare=4760.0,
        is_sold_out=False,
        is_valid=True,
    ))

    db.commit()
    db.close()

    yield

    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "APIx API"
    assert "/api/index/latest" in data["endpoints"]


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_latest_index_endpoint(client):
    response = client.get("/api/index/latest")
    assert response.status_code == 200
    data = response.json()
    assert "index_date" in data
    assert data["apix_value"] == 110.0
    assert data["routes_covered"] == len(ROUTE_BASKET)


def test_timeseries_endpoint(client):
    response = client.get("/api/index/timeseries?days=60")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert "date" in data[0]
    assert "apix" in data[0]


def test_routes_list_endpoint(client):
    response = client.get("/api/routes")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == len(ROUTE_BASKET)


def test_routes_heatmap_endpoint(client):
    response = client.get("/api/routes/heatmap")
    assert response.status_code == 200
    data = response.json()
    assert "as_of" in data
    assert "routes" in data
    assert len(data["routes"]) == len(ROUTE_BASKET)


def test_elasticity_endpoint(client):
    response = client.get("/api/routes/DEL-BOM/elasticity")
    assert response.status_code == 200
    data = response.json()
    assert data["route_code"] == "DEL-BOM"
    assert len(data["curve"]) == 5


def test_route_history_endpoint(client):
    response = client.get("/api/routes/DEL-BOM/history?days=60&ap=15")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_quotes_summary_endpoint(client):
    response = client.get("/api/quotes/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["total_quotes_collected"] >= 1
    assert data["basket_size"] == len(ROUTE_BASKET)


def test_auth_login_success(client):
    response = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "adminpass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "admin"


def test_auth_login_failure(client):
    response = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_auth_me_endpoint(client):
    token = create_access_token("admin", "admin")
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "admin"
    assert data["role"] == "admin"


def test_admin_api_keys_endpoint(client):
    token = create_access_token("admin", "admin")
    response = client.post(
        "/api/admin/api-keys",
        headers={"Authorization": f"Bearer {token}"},
        json={"organization": "NSO - Central Statistical Office", "contact_email": "nso@gov.in"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["api_key"].startswith("apix_")
    assert data["organization"] == "NSO - Central Statistical Office"


def test_dgca_backtest_endpoint(client):
    response = client.get("/api/validation/dgca-backtest")
    assert response.status_code == 200
    data = response.json()
    assert "apix_pct_change" in data
    assert "reference_pct_change" in data


def test_best_time_to_book_endpoint(client):
    response = client.get("/api/routes/DEL-BOM/best-time-to-book")
    assert response.status_code == 200
    data = response.json()
    assert data["route_code"] == "DEL-BOM"
    assert "recommended_window" in data
    assert "confidence" in data


def test_active_alerts_endpoint(client):
    response = client.get("/api/alerts/active")
    assert response.status_code == 200
    data = response.json()
    assert "alerts" in data
    assert "alert_count" in data


def test_cpi_contribution_simulation_endpoint(client):
    response = client.get("/api/simulation/cpi-contribution?air_travel_share_pct=8.0")
    assert response.status_code == 200
    data = response.json()
    assert "implied_overall_cpi_contribution_pct_points" in data
