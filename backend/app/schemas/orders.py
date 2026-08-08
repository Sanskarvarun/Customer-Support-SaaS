from datetime import datetime
from decimal import Decimal
from typing import Optional, List

from pydantic import BaseModel


class ProductResponse(BaseModel):
    id: int
    name: str
    category: Optional[str]
    price: Decimal
    sku: str

    model_config = {"from_attributes": True}


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product: Optional[ProductResponse]
    quantity: int
    unit_price: Decimal

    model_config = {"from_attributes": True}


class PaymentResponse(BaseModel):
    id: int
    payment_method: str
    payment_status: str
    transaction_id: Optional[str]
    amount: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    id: int
    order_number: str
    status: str
    total_amount: Decimal
    tracking_number: Optional[str]
    estimated_delivery: Optional[datetime]
    delivered_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = []
    payment: Optional[PaymentResponse] = None
    item_count: int = 0

    model_config = {"from_attributes": True}


class ReturnRequestResponse(BaseModel):
    id: int
    order_id: int
    reason: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CreateReturnRequest(BaseModel):
    order_number: str
    reason: str
