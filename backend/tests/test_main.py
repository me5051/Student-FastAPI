import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app, Base, get_db


# Create a separate in-memory test database
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(bind=test_engine)


# Override the application's database dependency
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_register_user(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "test@example.com",
            "password": "password123"
        }
    )

    assert response.status_code == 201
    assert response.json()["message"] == "Account created"
    assert response.json()["role"] == "student"


def test_login_user(client):
    client.post(
        "/auth/register",
        json={
            "email": "test@example.com",
            "password": "password123"
        }
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "password123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_with_wrong_password(client):
    client.post(
        "/auth/register",
        json={
            "email": "test@example.com",
            "password": "password123"
        }
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 401

def test_students_requires_authentication(client):
    response = client.get("/students")

    assert response.status_code == 401


def test_student_can_view_students(client):
    # Register a student
    client.post(
        "/auth/register",
        json={
            "email": "student@example.com",
            "password": "password123"
        }
    )

    # Log in
    login = client.post(
        "/auth/login",
        data={
            "username": "student@example.com",
            "password": "password123"
        }
    )

    token = login.json()["access_token"]

    # Access the students endpoint
    response = client.get(
        "/students",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_student_cannot_add_student(client):
    # Register a regular student
    client.post(
        "/auth/register",
        json={
            "email": "student@example.com",
            "password": "password123"
        }
    )

    # Log in
    login = client.post(
        "/auth/login",
        data={
            "username": "student@example.com",
            "password": "password123"
        }
    )

    token = login.json()["access_token"]

    # Attempt to add a student
    response = client.post(
        "/students",
        json={
            "name": "Test Student",
            "email": "newstudent@example.com",
            "course": "Computer Engineering"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
    