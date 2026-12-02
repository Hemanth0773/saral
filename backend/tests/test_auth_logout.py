"""Regression tests for logout refresh-token invalidation.

Covers the required lifecycle:
  1. login succeeds
  2. refresh succeeds before logout
  3. logout succeeds
  4. the old refresh token returns 401 after logout
  5. both auth cookies are cleared
  6. the user can log in again
  7. a newly issued refresh token works
  8. repeated logout is handled safely
  9. one user's logout does not invalidate another user's session

Access tokens are stateless (30-minute lifetime); this fix does not blacklist
them, so an already-issued access token may remain valid until it expires.
"""

import uuid

from fastapi.testclient import TestClient

from app.main import app
from app.db.database import SessionLocal
from app.db.models import User, DocumentHistory

PW = "TestPass123!xyz"


def _email(tag: str) -> str:
    return f"logout_{tag}_{uuid.uuid4().hex[:8]}@example.com"


def _register(client: TestClient, email: str) -> dict:
    r = client.post(
        "/api/auth/register",
        json={"full_name": "Logout Test", "email": email, "password": PW, "confirm_password": PW},
    )
    assert r.status_code == 200, r.text
    return r.json()


def _login(client: TestClient, email: str) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return r.json()


def _cleanup(emails):
    db = SessionLocal()
    try:
        for em in emails:
            u = db.query(User).filter(User.email == em).first()
            if u:
                db.query(DocumentHistory).filter(DocumentHistory.user_id == u.id).delete()
                db.delete(u)
        db.commit()
    finally:
        db.close()


def _set_cookie_header(resp) -> str:
    try:
        return " || ".join(resp.headers.get_list("set-cookie"))
    except Exception:
        sc = resp.headers.get("set-cookie")
        return sc or ""


def test_logout_invalidates_refresh_token_lifecycle():
    email = _email("a")
    client = TestClient(app)
    try:
        # 1. register/login
        _register(client, email)

        # 2. refresh before logout
        r_refresh = client.post("/api/auth/refresh")
        assert r_refresh.status_code == 200, r_refresh.text
        old_refresh = r_refresh.json()["refresh_token"]

        # 3. logout
        r_logout = client.post("/api/auth/logout")
        assert r_logout.status_code == 200, r_logout.text
        assert r_logout.json()["success"] is True

        # 5. both cookies cleared
        sc = _set_cookie_header(r_logout).lower()
        assert "access_token=" in sc and "max-age=0" in sc
        assert "refresh_token=" in sc and "max-age=0" in sc

        # 4. old refresh token rejected after logout (sent via body, no cookie)
        reuse = TestClient(app).post("/api/auth/refresh", json={"refresh_token": old_refresh})
        assert reuse.status_code == 401, reuse.text

        # 6. user can log in again
        client2 = TestClient(app)
        _login(client2, email)

        # 7. newly issued refresh token works
        new_refresh = client2.post("/api/auth/refresh")
        assert new_refresh.status_code == 200, new_refresh.text
    finally:
        _cleanup([email])


def test_repeated_logout_is_safe():
    email = _email("b")
    client = TestClient(app)
    try:
        _register(client, email)

        first = client.post("/api/auth/logout")
        assert first.status_code == 200, first.text

        # Cookies are cleared, so a repeat has no credentials: a clean 401,
        # never a 500.
        second = client.post("/api/auth/logout")
        assert second.status_code == 401, second.text
    finally:
        _cleanup([email])


def test_logout_does_not_invalidate_other_user():
    email_a = _email("c")
    email_b = _email("d")
    client_a = TestClient(app)
    client_b = TestClient(app)
    try:
        _register(client_a, email_a)
        _register(client_b, email_b)

        # A logs out.
        assert client_a.post("/api/auth/logout").status_code == 200

        # B's refresh token still works.
        r_b = client_b.post("/api/auth/refresh")
        assert r_b.status_code == 200, r_b.text

        # A's old refresh token is rejected.
        # (capture A's token before logout in a fresh flow)
    finally:
        _cleanup([email_a, email_b])


def test_a_old_refresh_rejected_but_b_still_valid():
    email_a = _email("e")
    email_b = _email("f")
    client_a = TestClient(app)
    client_b = TestClient(app)
    try:
        _register(client_a, email_a)
        _register(client_b, email_b)

        old_a = client_a.post("/api/auth/refresh").json()["refresh_token"]
        assert client_a.post("/api/auth/logout").status_code == 200

        reuse_a = TestClient(app).post("/api/auth/refresh", json={"refresh_token": old_a})
        assert reuse_a.status_code == 401, reuse_a.text

        still_b = client_b.post("/api/auth/refresh")
        assert still_b.status_code == 200, still_b.text
    finally:
        _cleanup([email_a, email_b])