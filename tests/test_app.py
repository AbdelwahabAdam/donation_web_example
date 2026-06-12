"""Application tests."""

from datetime import date
from pathlib import Path

import pytest
from paste.deploy import loadapp
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from webtest import TestApp

from donation_system.models import Base, Donor, User
from donation_system.services.passwords import hash_password

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app(tmp_path):
    db_path = tmp_path / "test.db"
    ini_path = tmp_path / "test.ini"
    ini_path.write_text(
        f"""[app:main]
use = egg:donation-system
pyramid.includes = pyramid_tm
sqlalchemy.url = sqlite:///{db_path.as_posix()}
secret = test-secret
session_secret = test-session-secret
""",
        encoding="utf-8",
    )
    return loadapp(f"config:{ini_path}")


@pytest.fixture
def testapp(app, tmp_path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    from donation_system.services.schema import ensure_donor_schema

    ensure_donor_schema(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    session.add(
        User(
            username="admin",
            full_name="Admin User",
            role="admin",
            password_hash=hash_password("admin12345"),
        )
    )
    session.add(
        Donor(
            name="Test Donor",
            phone="+20 100 111 2222",
            email="test@email.com",
            address="1 Test Street",
            city="Cairo",
            preferred_payment_method="Cash",
        )
    )
    session.commit()
    session.close()
    return TestApp(app)


@pytest.fixture
def auth_client(testapp):
    resp = testapp.post("/login", {"username": "admin", "password": "admin12345"})
    assert resp.status_int == 302
    return testapp


def test_login_page(testapp):
    resp = testapp.get("/login")
    assert resp.status_int == 200
    assert "Sign In" in resp.text


def test_unauthenticated_redirect(testapp):
    resp = testapp.get("/", status=302)
    assert "/login" in resp.location


def test_login_success(auth_client):
    resp = auth_client.get("/")
    assert resp.status_int == 200
    assert "Dashboard" in resp.text


def test_create_donation(auth_client):
    resp = auth_client.get("/donations/new")
    assert resp.status_int == 200

    resp = auth_client.post(
        "/donations/new",
        {
            "donor_id": "1",
            "amount": "500",
            "currency": "EGP",
            "donation_date": date.today().isoformat(),
            "payment_method": "Cash",
            "notes": "Test donation",
        },
    )
    assert resp.status_int == 302

    resp = auth_client.get("/donations?donor_name=Test")
    assert resp.status_int == 200
    assert "Test Donor" in resp.text


def test_daily_report(auth_client):
    resp = auth_client.get("/reports/daily")
    assert resp.status_int == 200
    assert "Daily Report" in resp.text


def test_profile_password_change(auth_client):
    resp = auth_client.post(
        "/profile",
        {
            "action": "change_password",
            "current_password": "admin12345",
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        },
    )
    assert resp.status_int == 200
    assert "Password changed" in resp.text


def test_report_emails_ui(auth_client):
    resp = auth_client.get("/report-emails")
    assert resp.status_int == 200
    assert "Report Emails" in resp.text
    assert "Add Recipient" in resp.text

    resp = auth_client.post(
        "/report-emails/add",
        {"email": "admin@example.com", "name": "Admin", "as_admin": "on"},
    )
    assert resp.status_int == 302

    resp = auth_client.get("/report-emails")
    assert "admin@example.com" in resp.text
    assert "Admin (To)" in resp.text


def test_donor_crud(auth_client):
    resp = auth_client.post(
        "/donors/new",
        {
            "name": "Summer Donor",
            "phone": "+20 122 333 4444",
            "email": "summer@email.com",
            "address": "5 Nile Corniche",
            "city": "Cairo",
            "preferred_payment_method": "Bank Transfer",
            "notes": "New supporter",
        },
    )
    assert resp.status_int == 302

    resp = auth_client.get("/donors?name=Summer")
    assert resp.status_int == 200
    assert "Summer Donor" in resp.text
