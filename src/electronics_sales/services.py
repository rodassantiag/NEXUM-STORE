from __future__ import annotations

from datetime import datetime, timedelta

from electronics_sales.domain.exceptions import (
    AppointmentConflictError,
    AuthenticationError,
    InsufficientStockError,
    InvalidAppointmentError,
    NotFoundError,
)
from electronics_sales.domain.models import (
    Appointment,
    Notification,
    Role,
    Sale,
    SaleLine,
    User,
    new_id,
)
from electronics_sales.repositories import InMemoryStore
from electronics_sales.security import issue_token, verify_password


class AuthService:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def login(self, email: str, password: str) -> str:
        user = self.store.get_user_by_email(email)
        if user is None or not user.active or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid credentials")
        return issue_token(user)


class NotificationService:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def queue(self, recipient: str, subject: str, body: str) -> Notification:
        notification = Notification(new_id(), recipient, subject, body)
        self.store.save_notification(notification)
        return notification


class SalesService:
    def __init__(self, store: InMemoryStore, notifications: NotificationService) -> None:
        self.store = store
        self.notifications = notifications

    def create_sale(
        self, seller: User, customer_email: str, items: list[dict[str, int | str]]
    ) -> Sale:
        if not items:
            raise ValueError("A sale requires at least one item")

        with self.store.lock:
            lines: list[SaleLine] = []
            for item in items:
                try:
                    product = self.store.get_product(str(item["product_id"]))
                except NotFoundError as exc:
                    raise NotFoundError("Sale references an unknown product") from exc
                quantity = int(item["quantity"])
                if quantity <= 0:
                    raise ValueError("Item quantity must be positive")
                if product.stock < quantity:
                    raise InsufficientStockError(f"Insufficient stock for {product.sku}")
                lines.append(SaleLine(product.id, quantity, product.unit_price))

            for line in lines:
                self.store.products[line.product_id].stock -= line.quantity

            sale = Sale(
                new_id(),
                seller.id,
                customer_email,
                tuple(lines),
                sum(line.subtotal for line in lines),
            )
            self.store.save_sale(sale)
            self.notifications.queue(
                customer_email, "Sale confirmation", f"Sale {sale.id} total: {sale.total}"
            )
            return sale


class AppointmentService:
    SLOT_MINUTES = 60

    def __init__(self, store: InMemoryStore, notifications: NotificationService) -> None:
        self.store = store
        self.notifications = notifications

    def schedule(
        self,
        *,
        customer_email: str,
        technician_id: str,
        device: str,
        starts_at: datetime,
        issue_description: str,
    ) -> Appointment:
        with self.store.lock:
            if starts_at.tzinfo is None:
                starts_at = starts_at.replace(tzinfo=datetime.now().astimezone().tzinfo)
            if starts_at <= datetime.now(starts_at.tzinfo):
                raise InvalidAppointmentError("Appointment must be scheduled in the future")

            technician = self.store.get_user(technician_id)
            if technician.role is not Role.TECHNICIAN:
                raise NotFoundError("Technician not found")

            requested_end = starts_at + timedelta(minutes=self.SLOT_MINUTES)
            for appointment in self.store.appointments.values():
                current_end = appointment.starts_at + timedelta(minutes=self.SLOT_MINUTES)
                overlaps = starts_at < current_end and requested_end > appointment.starts_at
                if (
                    appointment.technician_id == technician_id
                    and appointment.status == "scheduled"
                    and overlaps
                ):
                    raise AppointmentConflictError(
                        "Technician already has an appointment in this slot"
                    )

            appointment = Appointment(
                new_id(), customer_email, technician_id, device, starts_at, issue_description
            )
            self.store.save_appointment(appointment)
            self.notifications.queue(
                customer_email,
                "Technical appointment scheduled",
                f"Appointment {appointment.id} starts at {appointment.starts_at.isoformat()}",
            )
            return appointment


class ReportService:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def dashboard(self) -> dict[str, object]:
        snapshot = self.store.snapshot()
        products = snapshot["products"]
        sales = snapshot["sales"]
        appointments = snapshot["appointments"]
        notifications = snapshot["notifications"]
        return {
            "total_sales": sum(sale.total for sale in sales),
            "sales_count": len(sales),
            "scheduled_appointments": len([a for a in appointments if a.status == "scheduled"]),
            "low_stock_skus": [p.sku for p in products if p.stock <= p.minimum_stock],
            "queued_notifications": len([n for n in notifications if n.status == "queued"]),
        }
