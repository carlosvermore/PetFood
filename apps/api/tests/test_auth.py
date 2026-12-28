"""Pruebas de registro, login, tokens, perfil y control de acceso."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.helpers import (
    admin_login,
    bearer,
    create_user,
    register_customer,
)


def test_register_login_and_me(client: TestClient) -> None:
    tokens = register_customer(client, email="Ana.Perez@Example.com", name="  Ana Perez  ")
    assert tokens["token_type"] == "bearer"
    assert tokens["user"]["email"] == "ana.perez@example.com"
    assert tokens["user"]["role"] == "CUSTOMER"
    headers = bearer(tokens)

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["name"] == "Ana Perez"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ANA.PEREZ@example.com", "password": "Cliente123!"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == tokens["user"]["id"]


def test_register_validation_and_duplicates(client: TestClient) -> None:
    weak = client.post(
        "/api/v1/auth/register",
        json={"name": "Luis", "email": "luis@example.com", "password": "sololetras"},
    )
    assert weak.status_code == 422
    assert weak.json()["error"]["code"] == "validation_error"

    register_customer(client, email="duplicado@example.com")
    duplicate = client.post(
        "/api/v1/auth/register",
        json={"name": "Otro", "email": "DUPLICADO@example.com", "password": "Cliente123!"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "conflict"


def test_login_failures_and_throttle(client: TestClient) -> None:
    register_customer(client, email="bloqueo@example.com")
    for _ in range(5):
        wrong = client.post(
            "/api/v1/auth/login",
            json={"email": "bloqueo@example.com", "password": "Incorrecta123"},
        )
        assert wrong.status_code == 401
        assert wrong.json()["error"]["message"] == "Correo o contrasena incorrectos"

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "bloqueo@example.com", "password": "Cliente123!"},
    )
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0

    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nadie@example.com", "password": "Cliente123!"},
    )
    assert unknown.status_code == 401


def test_refresh_rotation_and_reuse_detection(client: TestClient) -> None:
    tokens = register_customer(client, email="refresh@example.com")
    first_refresh = tokens["refresh_token"]

    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert rotated.status_code == 200
    second = rotated.json()
    assert second["refresh_token"] != first_refresh

    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert reused.status_code == 401
    assert "reutilizado" in reused.json()["error"]["message"]

    # La reutilización revoca todas las sesiones, incluido el refresh rotado.
    after_reuse = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": second["refresh_token"]}
    )
    assert after_reuse.status_code == 401

    invalid = client.post("/api/v1/auth/refresh", json={"refresh_token": "x" * 40})
    assert invalid.status_code == 401


def test_logout_revokes_refresh_token(client: TestClient) -> None:
    tokens = register_customer(client, email="logout@example.com")
    assert (
        client.post(
            "/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}
        ).status_code
        == 204
    )
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        ).status_code
        == 401
    )
    # Un segundo logout es idempotente.
    assert (
        client.post(
            "/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}
        ).status_code
        == 204
    )


def test_update_profile_and_change_password(client: TestClient) -> None:
    tokens = register_customer(client, email="perfil@example.com")
    headers = bearer(tokens)

    updated = client.patch(
        "/api/v1/auth/me", json={"name": "Nuevo Nombre", "phone": "3111111111"}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Nuevo Nombre"
    assert updated.json()["phone"] == "3111111111"

    bad = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "OtraCosa123", "new_password": "NuevaClave123"},
        headers=headers,
    )
    assert bad.status_code == 400

    changed = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Cliente123!", "new_password": "NuevaClave123"},
        headers=headers,
    )
    assert changed.status_code == 200
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "perfil@example.com", "password": "Cliente123!"}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "perfil@example.com", "password": "NuevaClave123"}
        ).status_code
        == 200
    )


def test_auth_required_and_roles(client: TestClient, admin_headers: dict[str, str]) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalido"}).status_code
        == 401
    )

    customer = register_customer(client, email="roles@example.com")
    customer_headers = bearer(customer)
    forbidden = client.get("/api/v1/admin/dashboard", headers=customer_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "forbidden"

    create_user(client, admin_headers, email="staff@example.com", role="STAFF", name="Empleado")
    staff_tokens = admin_login(client, "staff@example.com", "Interno123!")
    staff_headers = bearer(staff_tokens)
    assert client.get("/api/v1/admin/dashboard", headers=staff_headers).status_code == 200
    assert client.get("/api/v1/admin/users", headers=staff_headers).status_code == 403
    assert client.get("/api/v1/admin/settings", headers=staff_headers).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=staff_headers).status_code == 403

    # Desactivar un usuario invalida su acceso.
    user_id = customer["user"]["id"]
    disabled = client.patch(
        f"/api/v1/admin/users/{user_id}", json={"is_active": False}, headers=admin_headers
    )
    assert disabled.status_code == 200
    assert client.get("/api/v1/auth/me", headers=customer_headers).status_code == 401
    relogin = client.post(
        "/api/v1/auth/login", json={"email": "roles@example.com", "password": "Cliente123!"}
    )
    assert relogin.status_code == 403
