from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from electronics_sales.domain.exceptions import InsufficientStockError
from electronics_sales.repositories import InMemoryStore
from electronics_sales.services import NotificationService, SalesService


def make_service() -> tuple[InMemoryStore, SalesService]:
    store = InMemoryStore()
    store.seed_demo_data()
    return store, SalesService(store, NotificationService(store))


def test_sale_decrements_stock_and_queues_confirmation() -> None:
    store, service = make_service()
    seller = store.get_user("u-seller")

    sale = service.create_sale(
        seller,
        "customer@example.com",
        [{"product_id": "p-laptop", "quantity": 2}],
    )

    assert sale.total == 7_000_000
    assert store.get_product("p-laptop").stock == 3
    assert len(store.notifications) == 1


def test_sale_rejects_insufficient_stock_without_partial_changes() -> None:
    store, service = make_service()
    seller = store.get_user("u-seller")

    with pytest.raises(InsufficientStockError):
        service.create_sale(
            seller,
            "customer@example.com",
            [{"product_id": "p-laptop", "quantity": 6}],
        )

    assert store.get_product("p-laptop").stock == 5
    assert store.sales == {}
    assert store.notifications == {}


def test_concurrent_sales_do_not_oversell_inventory() -> None:
    store, service = make_service()
    seller = store.get_user("u-seller")

    def buy_one() -> bool:
        try:
            service.create_sale(
                seller,
                "customer@example.com",
                [{"product_id": "p-laptop", "quantity": 1}],
            )
            return True
        except InsufficientStockError:
            return False

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: buy_one(), range(8)))

    assert results.count(True) == 5
    assert results.count(False) == 3
    assert store.get_product("p-laptop").stock == 0
