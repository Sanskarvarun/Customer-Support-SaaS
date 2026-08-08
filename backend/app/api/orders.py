from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.order import Order
from app.schemas.orders import OrderResponse, OrderItemResponse, PaymentResponse, ProductResponse
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("", response_model=list[OrderResponse])
async def list_my_orders(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all orders for the current user."""
    result = await db.execute(
        select(Order)
        .where(Order.user_id == current_user.id)
        .options(
            selectinload(Order.items).selectinload(Order.items.property.mapper.class_.product),
            selectinload(Order.payment),
        )
        .order_by(Order.created_at.desc())
    )
    orders = result.scalars().all()

    return [_order_to_response(o) for o in orders]


@router.get("/{order_number}", response_model=OrderResponse)
async def get_order(
    order_number: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific order — enforces ownership."""
    result = await db.execute(
        select(Order)
        .where(Order.order_number == order_number)
        .options(
            selectinload(Order.items).selectinload(Order.items.property.mapper.class_.product),
            selectinload(Order.payment),
        )
    )
    order = result.scalar_one_or_none()

    # Return 404 for non-existent AND unauthorized orders — never leak existence
    if order is None or order.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Order not found")

    return _order_to_response(order)


def _order_to_response(order: Order) -> OrderResponse:
    items = []
    for item in order.items:
        product = None
        if item.product:
            product = ProductResponse(
                id=item.product.id,
                name=item.product.name,
                category=item.product.category,
                price=item.product.price,
                sku=item.product.sku,
            )
        items.append(OrderItemResponse(
            id=item.id,
            product_id=item.product_id,
            product=product,
            quantity=item.quantity,
            unit_price=item.unit_price,
        ))

    payment = None
    if order.payment:
        payment = PaymentResponse(
            id=order.payment.id,
            payment_method=order.payment.payment_method,
            payment_status=order.payment.payment_status.value,
            transaction_id=order.payment.transaction_id,
            amount=order.payment.amount,
            created_at=order.payment.created_at,
        )

    return OrderResponse(
        id=order.id,
        order_number=order.order_number,
        status=order.status.value,
        total_amount=order.total_amount,
        tracking_number=order.tracking_number,
        estimated_delivery=order.estimated_delivery,
        delivered_at=order.delivered_at,
        created_at=order.created_at,
        updated_at=order.updated_at,
        items=items,
        payment=payment,
        item_count=len(items),
    )
