from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from electronics_sales.api.dependencies import get_store, require_roles
from electronics_sales.api.schemas import (
    AppointmentResponse,
    CreateAppointmentRequest,
    CreateSaleRequest,
    LoginRequest,
    ProductResponse,
    SaleResponse,
    TokenResponse,
)
from electronics_sales.domain.exceptions import (
    AppointmentConflictError,
    AuthenticationError,
    InsufficientStockError,
    InvalidAppointmentError,
    NotFoundError,
)
from electronics_sales.domain.models import Role, User
from electronics_sales.repositories import InMemoryStore
from electronics_sales.services import (
    AppointmentService,
    AuthService,
    NotificationService,
    ReportService,
    SalesService,
)

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, store: InMemoryStore = Depends(get_store)) -> TokenResponse:
    try:
        token = AuthService(store).login(payload.email, payload.password)
        return TokenResponse(access_token=token)
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.get("/products", response_model=list[ProductResponse])
def list_products(store: InMemoryStore = Depends(get_store)) -> list[ProductResponse]:
    return [ProductResponse(**product.__dict__) for product in store.list_products()]


@router.post("/sales", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
@router.post("/ventas", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
def create_sale(
    payload: CreateSaleRequest,
    request: Request,
    seller: User = Depends(require_roles(Role.ADMIN, Role.SELLER)),
) -> SaleResponse:
    service = SalesService(request.app.state.store, NotificationService(request.app.state.store))
    try:
        sale = service.create_sale(
            seller,
            payload.customer_email,
            [item.model_dump() for item in payload.items],
        )
    except InsufficientStockError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return SaleResponse(
        id=sale.id,
        customer_email=sale.customer_email,
        total=sale.total,
        lines=[line.__dict__ for line in sale.lines],
    )


@router.post(
    "/appointments", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED
)
@router.post("/citas", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def schedule_appointment(
    payload: CreateAppointmentRequest,
    request: Request,
    user: User = Depends(require_roles(Role.ADMIN, Role.SELLER, Role.TECHNICIAN, Role.CUSTOMER)),
) -> AppointmentResponse:
    service = AppointmentService(
        request.app.state.store, NotificationService(request.app.state.store)
    )
    appointment_payload = payload.model_dump()
    if user.role is Role.CUSTOMER:
        appointment_payload["customer_email"] = user.email
    try:
        appointment = service.schedule(**appointment_payload)
    except AppointmentConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidAppointmentError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return AppointmentResponse(**appointment.__dict__)


@router.get("/reports/dashboard")
@router.get("/reportes/dashboard")
def dashboard(request: Request, _: User = Depends(require_roles(Role.ADMIN))) -> dict[str, object]:
    return ReportService(request.app.state.store).dashboard()
