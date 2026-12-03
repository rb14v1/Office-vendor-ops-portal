from datetime import datetime, timedelta, timezone

import jwt
from bson import ObjectId

from app.config import get_settings
from tests.helpers import PASSWORD, insert_user, login_headers


def test_health_reports_database_up(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


def test_unknown_api_route_returns_404(client):
    assert client.get("/api/does-not-exist").status_code == 404


def test_register_creates_viewer_and_returns_token(client, mongo_db):
    response = client.post(
        "/api/auth/register",
        json={"name": "New Joiner", "email": "New.Joiner@vendorops.in", "password": "Secret123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "viewer"
    assert body["user"]["email"] == "new.joiner@vendorops.in"
    assert "password_hash" not in body["user"]
    assert mongo_db.users.count_documents({}) == 1


def test_register_duplicate_email_conflicts(client):
    payload = {"name": "Dup User", "email": "dup@vendorops.in", "password": "Secret123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409


def test_register_duplicate_email_different_case_conflicts(client):
    client.post("/api/auth/register", json={"name": "Dup User", "email": "dup@vendorops.in", "password": "Secret123"})
    response = client.post(
        "/api/auth/register", json={"name": "Dup User", "email": "DUP@vendorops.in", "password": "Secret123"}
    )
    assert response.status_code == 409


def test_register_rejects_invalid_email(client):
    response = client.post("/api/auth/register", json={"name": "Bad Mail", "email": "not-an-email", "password": "Secret123"})
    assert response.status_code == 422


def test_register_rejects_short_password(client):
    response = client.post("/api/auth/register", json={"name": "Short Pw", "email": "s@vendorops.in", "password": "abc"})
    assert response.status_code == 422


def test_register_rejects_password_over_72_bytes(client):
    response = client.post(
        "/api/auth/register", json={"name": "Long Pw", "email": "l@vendorops.in", "password": "x" * 73}
    )
    assert response.status_code == 422


def test_register_rejects_short_name(client):
    response = client.post("/api/auth/register", json={"name": "A", "email": "a@vendorops.in", "password": "Secret123"})
    assert response.status_code == 422


def test_login_returns_token_for_valid_credentials(client, mongo_db):
    insert_user(mongo_db, "ops_manager", "ops@vendorops.in")
    response = client.post("/api/auth/login", json={"email": "ops@vendorops.in", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "ops_manager"


def test_login_email_is_case_insensitive(client, mongo_db):
    insert_user(mongo_db, "admin", "admin@vendorops.in")
    response = client.post("/api/auth/login", json={"email": "ADMIN@VendorOps.in", "password": PASSWORD})
    assert response.status_code == 200


def test_login_wrong_password_is_rejected(client, mongo_db):
    insert_user(mongo_db, "admin", "admin@vendorops.in")
    response = client.post("/api/auth/login", json={"email": "admin@vendorops.in", "password": "WrongPass1"})
    assert response.status_code == 401


def test_login_unknown_email_is_rejected(client):
    response = client.post("/api/auth/login", json={"email": "ghost@vendorops.in", "password": PASSWORD})
    assert response.status_code == 401


def test_login_requires_password_field(client):
    assert client.post("/api/auth/login", json={"email": "admin@vendorops.in"}).status_code == 422


def test_me_returns_current_user(client, admin_h):
    response = client.get("/api/auth/me", headers=admin_h)
    assert response.status_code == 200
    assert response.json()["role"] == "admin"
    assert "password_hash" not in response.json()


def test_me_without_token_is_unauthorised(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_malformed_token_is_unauthorised(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert response.status_code == 401


def test_me_with_wrong_scheme_is_unauthorised(client, admin_h):
    token = admin_h["Authorization"].split(" ", 1)[1]
    assert client.get("/api/auth/me", headers={"Authorization": f"Basic {token}"}).status_code == 401


def test_me_with_token_signed_by_other_secret_is_rejected(client, mongo_db):
    user_id = insert_user(mongo_db, "admin", "forged@vendorops.in")
    forged = jwt.encode({"sub": user_id, "role": "admin", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}, "other-secret-value-long-enough-123", algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_me_with_expired_token_is_rejected(client, mongo_db):
    user_id = insert_user(mongo_db, "admin", "expired@vendorops.in")
    settings = get_settings()
    expired = jwt.encode(
        {"sub": user_id, "role": "admin", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_me_for_deleted_user_is_rejected(client, mongo_db):
    user_id = insert_user(mongo_db, "viewer", "gone@vendorops.in")
    headers = login_headers(client, "gone@vendorops.in")
    mongo_db.users.delete_one({"_id": ObjectId(user_id)})
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_admin_can_list_users_without_password_hashes(client, admin_h, mongo_db):
    insert_user(mongo_db, "viewer", "v@vendorops.in")
    response = client.get("/api/users", headers=admin_h)
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert all("password_hash" not in user for user in response.json())


def test_non_admin_cannot_list_users(client, ops_h, viewer_h):
    assert client.get("/api/users", headers=ops_h).status_code == 403
    assert client.get("/api/users", headers=viewer_h).status_code == 403


def test_admin_can_change_another_users_role(client, admin_h, mongo_db):
    viewer_id = insert_user(mongo_db, "viewer", "promote@vendorops.in")
    response = client.patch(f"/api/users/{viewer_id}/role", json={"role": "employee"}, headers=admin_h)
    assert response.status_code == 200
    assert response.json()["role"] == "employee"


def test_admin_cannot_change_own_role(client, admin_h):
    me = client.get("/api/auth/me", headers=admin_h).json()
    response = client.patch(f"/api/users/{me['id']}/role", json={"role": "viewer"}, headers=admin_h)
    assert response.status_code == 400


def test_role_update_unknown_user_returns_404(client, admin_h):
    response = client.patch("/api/users/64b000000000000000000000/role", json={"role": "viewer"}, headers=admin_h)
    assert response.status_code == 404


def test_role_update_invalid_id_returns_404(client, admin_h):
    assert client.patch("/api/users/not-an-id/role", json={"role": "viewer"}, headers=admin_h).status_code == 404


def test_role_update_rejects_unknown_role(client, admin_h, mongo_db):
    viewer_id = insert_user(mongo_db, "viewer", "bad@vendorops.in")
    response = client.patch(f"/api/users/{viewer_id}/role", json={"role": "superuser"}, headers=admin_h)
    assert response.status_code == 422


def test_non_admin_cannot_change_roles(client, ops_h, mongo_db):
    viewer_id = insert_user(mongo_db, "viewer", "target@vendorops.in")
    response = client.patch(f"/api/users/{viewer_id}/role", json={"role": "admin"}, headers=ops_h)
    assert response.status_code == 403
