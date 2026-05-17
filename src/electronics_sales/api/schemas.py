from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProductResponse(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    unit_price: int
    stock: int


class SaleItemRequest(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)


class CreateSaleRequest(BaseModel):
    customer_email: EmailStr
    items: list[SaleItemRequest] = Field(min_length=1)


class SaleResponse(BaseModel):
    id: str
    customer_email: EmailStr
    total: int
    lines: list[dict[str, int | str]]


class CreateAppointmentRequest(BaseModel):
    customer_email: EmailStr
    technician_id: str
    device: str = Field(min_length=2)
    starts_at: datetime
    issue_description: str = Field(min_length=5)


class AppointmentResponse(BaseModel):
    id: str
    customer_email: EmailStr
    technician_id: str
    device: str
    starts_at: datetime
    status: str
