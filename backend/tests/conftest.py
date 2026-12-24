
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base, get_db
from app.main import app
from app.models import Restaurant, Dish


@pytest.fixture
def test_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        db.add_all([
            Restaurant(
                id="R001",
                name="Test South Kitchen",
                city="Hyderabad",
                cuisine="South Indian",
                description="Test restaurant",
                lat=17.385,
                lng=78.4867,
                rating=4.5,
                open_hours="09:00-22:00",
                is_open=True,
                price_band=2,
            ),
            Restaurant(
                id="R002",
                name="Closed Test Kitchen",
                city="Hyderabad",
                cuisine="North Indian",
                description="Closed test restaurant",
                lat=17.4,
                lng=78.5,
                rating=4.2,
                open_hours="09:00-22:00",
                is_open=False,
                price_band=2,
            ),
            Restaurant(
                id="R003",
                name="Test Chinese Kitchen",
                city="Hyderabad",
                cuisine="Chinese",
                description="Second open restaurant",
                lat=17.39,
                lng=78.49,
                rating=4.0,
                open_hours="09:00-22:00",
                is_open=True,
                price_band=2,
            ),
        ])

        # Ensure parent restaurant rows exist before inserting dishes.
        db.flush()

        db.add_all([
            Dish(
                id="D0001",
                restaurant_id="R001",
                name="Test Veg Rice",
                veg_type="veg",
                jain_friendly=True,
                spice_level=1,
                allergens=["dairy"],
                price=120.0,
                prep_minutes=15,
                rating=4.5,
            ),
            Dish(
                id="D0002",
                restaurant_id="R001",
                name="Peanut Test Curry",
                veg_type="veg",
                jain_friendly=False,
                spice_level=2,
                allergens=["peanut"],
                price=180.0,
                prep_minutes=20,
                rating=4.2,
            ),
            Dish(
                id="D0003",
                restaurant_id="R001",
                name="Unknown Allergen Test Dish",
                veg_type="veg",
                jain_friendly=False,
                spice_level=1,
                allergens=[],
                price=150.0,
                prep_minutes=15,
                rating=4.0,
            ),
            Dish(
                id="D0004",
                restaurant_id="R001",
                name="Non Veg Test Curry",
                veg_type="nonveg",
                jain_friendly=False,
                spice_level=3,
                allergens=["fish"],
                price=220.0,
                prep_minutes=25,
                rating=4.3,
            ),
            Dish(
                id="D0005",
                restaurant_id="R003",
                name="Test Chinese Noodles",
                veg_type="veg",
                jain_friendly=False,
                spice_level=2,
                allergens=["soy"],
                price=160.0,
                prep_minutes=18,
                rating=4.1,
            ),
        ])

        db.commit()

    yield TestingSessionLocal

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_db):
    with test_db() as db:
        yield db


@pytest.fixture
def client(test_db):
    def override_get_db():
        db = test_db()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Hyderabad",
            "budget": 500,
        },
    )

    assert response.status_code == 200, response.text

    token = response.json()["token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def restricted_headers(client):
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Hyderabad",
            "budget": 500,
        },
    )

    assert response.status_code == 200, response.text

    token = response.json()["token"]

    return {"Authorization": f"Bearer {token}"}
