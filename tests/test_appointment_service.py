from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from electronics_sales.domain.exceptions import (
    AppointmentConflictError,
    InvalidAppointmentError,
    NotFoundError,
)
from electronics_sales.repositories import InMemoryStore
from electronics_sales.services import AppointmentService, NotificationService


def future_start(hours_from_now: int = 24) -> datetime:
    return (datetime.now(UTC) + timedelta(hours=hours_from_now)).replace(microsecond=0)


def test_schedule_rejects_same_technician_overlapping_slot() -> None:
    store = InMemoryStore()
    store.seed_demo_data()
    service = AppointmentService(store, NotificationService(store))
    starts_at = future_start()

    service.schedule(
        customer_email="first@example.com",
        technician_id="u-tech",
        device="Laptop",
        starts_at=starts_at,
        issue_description="Screen flickering",
    )

    with pytest.raises(AppointmentConflictError):
        service.schedule(
            customer_email="second@example.com",
            technician_id="u-tech",
            device="Desktop",
            starts_at=starts_at + timedelta(minutes=30),
            issue_description="No power after update",
        )


def test_schedule_allows_back_to_back_slots() -> None:
    store = InMemoryStore()
    store.seed_demo_data()
    service = AppointmentService(store, NotificationService(store))
    starts_at = future_start()

    first = service.schedule(
        customer_email="first@example.com",
        technician_id="u-tech",
        device="Laptop",
        starts_at=starts_at,
        issue_description="Screen flickering",
    )
    second = service.schedule(
        customer_email="second@example.com",
        technician_id="u-tech",
        device="Desktop",
        starts_at=starts_at + timedelta(hours=1),
        issue_description="No power after update",
    )

    assert first.id != second.id
    assert len(store.appointments) == 2
    assert len(store.notifications) == 2


def test_schedule_rejects_non_technician_user() -> None:
    store = InMemoryStore()
    store.seed_demo_data()
    service = AppointmentService(store, NotificationService(store))

    with pytest.raises(NotFoundError):
        service.schedule(
            customer_email="first@example.com",
            technician_id="u-seller",
            device="Laptop",
            starts_at=future_start(),
            issue_description="Screen flickering",
        )


def test_schedule_rejects_past_slot() -> None:
    store = InMemoryStore()
    store.seed_demo_data()
    service = AppointmentService(store, NotificationService(store))

    with pytest.raises(InvalidAppointmentError):
        service.schedule(
            customer_email="first@example.com",
            technician_id="u-tech",
            device="Laptop",
            starts_at=datetime(2020, 1, 1, 14, 0, tzinfo=UTC),
            issue_description="Screen flickering",
        )
