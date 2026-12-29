"""Fixtures compartidas de las pruebas de la API."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from petfood_api.config import Settings
from petfood_api.main import create_app

TEST_SECRET = "test-secret-key-for-petfood-suite-0123456789"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    seed_dir = tmp_path / "seed_media" / "products"
    seed_dir.mkdir(parents=True)
    (seed_dir / "adulto-premium-res-4kg.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    return Settings(
        data_dir=tmp_path / "data",
        seed_media_dir=tmp_path / "seed_media",
        web_dir=tmp_path / "no-web",
        jwt_secret=TEST_SECRET,
        access_token_minutes=30,
        refresh_token_days=7,
        login_max_attempts=5,
        login_lock_seconds=300,
        seed_default_admin=True,
        seed_demo_data=False,
        cors_origins="http://localhost:5173",
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_tokens(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@petfood.com", "password": "Admin1234!"},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def admin_headers(admin_tokens: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_tokens['access_token']}"}
