from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from electronics_sales.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def auth_header(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def seller_headers(client: TestClient) -> dict[str, str]:
    return auth_header(client, "seller@example.com", "seller-pass")


@pytest.fixture
def admin_headers(client: TestClient) -> dict[str, str]:
    return auth_header(client, "admin@example.com", "admin-pass")


@pytest.fixture
def tech_headers(client: TestClient) -> dict[str, str]:
    return auth_header(client, "tech@example.com", "tech-pass")


@pytest.fixture
def customer_headers(client: TestClient) -> dict[str, str]:
    return auth_header(client, "customer@example.com", "customer-pass")
