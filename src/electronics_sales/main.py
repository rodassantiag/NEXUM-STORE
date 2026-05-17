from __future__ import annotations

import json
import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from electronics_sales.api.routes import router
from electronics_sales.repositories import InMemoryStore

logger = logging.getLogger("electronics_sales")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Electronics Sales and Technical Support API",
        version="0.1.0",
        description="Entrega 3 API aligned with the TRD and Design Doc.",
    )
    store = InMemoryStore()
    store.seed_demo_data()
    app.state.store = store

    @app.middleware("http")
    async def request_logging(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            json.dumps(
                {
                    "event": "request_completed",
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
                separators=(",", ":"),
            )
        )
        response.headers["X-Process-Time-Ms"] = str(duration_ms)
        return response

    app.include_router(router, prefix="/api")
    return app


app = create_app()
