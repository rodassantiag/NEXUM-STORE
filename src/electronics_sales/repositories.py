from __future__ import annotations

from copy import deepcopy
from threading import RLock

from electronics_sales.domain.exceptions import NotFoundError
from electronics_sales.domain.models import Appointment, Notification, Product, Role, Sale, User
from electronics_sales.security import hash_password


class InMemoryStore:
    """Thread-safe repository adapter used by tests and local delivery."""

    def __init__(self) -> None:
        self._lock = RLock()
        self.users: dict[str, User] = {}
        self.products: dict[str, Product] = {}
        self.sales: dict[str, Sale] = {}
        self.appointments: dict[str, Appointment] = {}
        self.notifications: dict[str, Notification] = {}

    @property
    def lock(self) -> RLock:
        return self._lock

    def seed_demo_data(self) -> None:
        with self._lock:
            self.users = {
                "u-admin": User(
                    "u-admin", "admin@example.com", hash_password("admin-pass"), Role.ADMIN
                ),
                "u-seller": User(
                    "u-seller", "seller@example.com", hash_password("seller-pass"), Role.SELLER
                ),
                "u-tech": User(
                    "u-tech", "tech@example.com", hash_password("tech-pass"), Role.TECHNICIAN
                ),
                "u-customer": User(
                    "u-customer",
                    "customer@example.com",
                    hash_password("customer-pass"),
                    Role.CUSTOMER,
                ),
            }
            self.products = {
                "p-laptop": Product("p-laptop", "LAP-001", "Ultrabook 14", "laptops", 3_500_000, 5),
                "p-monitor": Product(
                    "p-monitor", "MON-027", "27 inch monitor", "monitors", 900_000, 8
                ),
                "p-keyboard": Product(
                    "p-keyboard", "KEY-010", "Mechanical keyboard", "accessories", 250_000, 15
                ),
            }
            self.sales = {}
            self.appointments = {}
            self.notifications = {}

    def get_user_by_email(self, email: str) -> User | None:
        with self._lock:
            return next((user for user in self.users.values() if user.email == email), None)

    def get_user(self, user_id: str) -> User:
        with self._lock:
            try:
                return self.users[user_id]
            except KeyError as exc:
                raise NotFoundError("User not found") from exc

    def list_products(self) -> list[Product]:
        with self._lock:
            return deepcopy(list(self.products.values()))

    def get_product(self, product_id: str) -> Product:
        with self._lock:
            try:
                return self.products[product_id]
            except KeyError as exc:
                raise NotFoundError("Product not found") from exc

    def save_sale(self, sale: Sale) -> None:
        with self._lock:
            self.sales[sale.id] = sale

    def save_appointment(self, appointment: Appointment) -> None:
        with self._lock:
            self.appointments[appointment.id] = appointment

    def save_notification(self, notification: Notification) -> None:
        with self._lock:
            self.notifications[notification.id] = notification

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "products": deepcopy(list(self.products.values())),
                "sales": deepcopy(list(self.sales.values())),
                "appointments": deepcopy(list(self.appointments.values())),
                "notifications": deepcopy(list(self.notifications.values())),
            }
