from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4


class Role(StrEnum):
    ADMIN = "admin"
    SELLER = "seller"
    TECHNICIAN = "technician"
    CUSTOMER = "customer"


@dataclass(frozen=True)
class User:
    id: str
    email: str
    password_hash: str
    role: Role
    active: bool = True


@dataclass
class Product:
    id: str
    sku: str
    name: str
    category: str
    unit_price: int
    stock: int
    minimum_stock: int = 2


@dataclass(frozen=True)
class SaleLine:
    product_id: str
    quantity: int
    unit_price: int

    @property
    def subtotal(self) -> int:
        return self.quantity * self.unit_price


@dataclass(frozen=True)
class Sale:
    id: str
    seller_id: str
    customer_email: str
    lines: tuple[SaleLine, ...]
    total: int
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class Appointment:
    id: str
    customer_email: str
    technician_id: str
    device: str
    starts_at: datetime
    issue_description: str
    status: str = "scheduled"


@dataclass(frozen=True)
class Notification:
    id: str
    recipient: str
    subject: str
    body: str
    status: str = "queued"
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


def new_id() -> str:
    return str(uuid4())
