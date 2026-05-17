from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient


def future_slot(hours_from_now: int = 24) -> str:
    return (datetime.now(UTC) + timedelta(hours=hours_from_now)).replace(microsecond=0).isoformat()


def test_login_rejects_bad_credentials(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login", json={"email": "seller@example.com", "password": "wrong"}
    )
    assert response.status_code == 401


def test_products_are_public_catalog(client: TestClient) -> None:
    response = client.get("/api/products")
    assert response.status_code == 200
    assert {product["sku"] for product in response.json()} >= {"LAP-001", "MON-027"}


def test_seller_can_create_sale_and_admin_can_see_report(
    client: TestClient, seller_headers: dict[str, str], admin_headers: dict[str, str]
) -> None:
    sale_response = client.post(
        "/api/sales",
        headers=seller_headers,
        json={
            "customer_email": "buyer@example.com",
            "items": [{"product_id": "p-monitor", "quantity": 2}],
        },
    )
    assert sale_response.status_code == 201, sale_response.text
    assert sale_response.json()["total"] == 1_800_000

    report_response = client.get("/api/reports/dashboard", headers=admin_headers)
    assert report_response.status_code == 200
    assert report_response.json()["sales_count"] == 1
    assert report_response.json()["queued_notifications"] == 1


def test_technician_cannot_create_sale(client: TestClient, tech_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/sales",
        headers=tech_headers,
        json={
            "customer_email": "buyer@example.com",
            "items": [{"product_id": "p-monitor", "quantity": 1}],
        },
    )
    assert response.status_code == 403


def test_appointment_conflict_returns_409(
    client: TestClient, seller_headers: dict[str, str]
) -> None:
    payload = {
        "customer_email": "buyer@example.com",
        "technician_id": "u-tech",
        "device": "Laptop",
        "starts_at": future_slot(),
        "issue_description": "Battery does not charge",
    }
    first = client.post("/api/appointments", headers=seller_headers, json=payload)
    second = client.post("/api/appointments", headers=seller_headers, json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_customer_can_schedule_appointment(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/citas",
        headers=customer_headers,
        json={
            "customer_email": "customer@example.com",
            "technician_id": "u-tech",
            "device": "Laptop",
            "starts_at": future_slot(25),
            "issue_description": "Device overheats under normal use",
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["customer_email"] == "customer@example.com"


def test_customer_cannot_schedule_for_another_email(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/citas",
        headers=customer_headers,
        json={
            "customer_email": "other@example.com",
            "technician_id": "u-tech",
            "device": "Laptop",
            "starts_at": future_slot(26),
            "issue_description": "Device overheats under normal use",
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["customer_email"] == "customer@example.com"


def test_unknown_product_returns_404(client: TestClient, seller_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/ventas",
        headers=seller_headers,
        json={
            "customer_email": "buyer@example.com",
            "items": [{"product_id": "missing-product", "quantity": 1}],
        },
    )

    assert response.status_code == 404


def test_invalid_technician_returns_404(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/citas",
        headers=customer_headers,
        json={
            "customer_email": "customer@example.com",
            "technician_id": "u-seller",
            "device": "Laptop",
            "starts_at": future_slot(27),
            "issue_description": "Device overheats under normal use",
        },
    )

    assert response.status_code == 404


def test_past_appointment_returns_422(client: TestClient, customer_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/citas",
        headers=customer_headers,
        json={
            "customer_email": "customer@example.com",
            "technician_id": "u-tech",
            "device": "Laptop",
            "starts_at": datetime(2020, 1, 1, 9, 0, tzinfo=UTC).isoformat(),
            "issue_description": "Device overheats under normal use",
        },
    )

    assert response.status_code == 422


def test_malformed_token_returns_401(client: TestClient) -> None:
    response = client.get("/api/reports/dashboard", headers={"Authorization": "Bearer a.b.c"})
    assert response.status_code == 401


def test_report_requires_admin(client: TestClient, seller_headers: dict[str, str]) -> None:
    response = client.get("/api/reports/dashboard", headers=seller_headers)
    assert response.status_code == 403
