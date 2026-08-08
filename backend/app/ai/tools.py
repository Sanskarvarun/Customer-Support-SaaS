"""
AI Tools — backend functions the LLM can invoke.
Each tool enforces ownership/business logic — the LLM never bypasses security.
"""
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import User
from app.models.order import Order, OrderStatus, Payment, PaymentStatus
from app.models.ticket import SupportTicket, TicketStatus, TicketCategory, TicketPriority
from app.models.return_request import ReturnRequest, ReturnStatus
from app.models.conversation import Conversation

logger = logging.getLogger(__name__)

# Return window in days
RETURN_WINDOW_DAYS = 14


def _serialize_order(order: Order) -> dict:
    """Convert Order model to a serializable dict for AI consumption."""
    items = []
    for item in order.items:
        items.append({
            "product_name": item.product.name if item.product else "Unknown",
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
        })

    return {
        "order_number": order.order_number,
        "status": order.status.value,
        "total_amount": float(order.total_amount),
        "tracking_number": order.tracking_number,
        "estimated_delivery": order.estimated_delivery.isoformat() if order.estimated_delivery else None,
        "delivered_at": order.delivered_at.isoformat() if order.delivered_at else None,
        "created_at": order.created_at.isoformat(),
        "items": items,
        "item_count": len(items),
    }


async def _get_order_for_user(
    order_number: str,
    user: User,
    db: AsyncSession,
) -> Optional[Order]:
    """Fetch an order and verify it belongs to the current user."""
    result = await db.execute(
        select(Order)
        .where(Order.order_number == order_number)
        .options(
            selectinload(Order.items).selectinload(Order.items.property.mapper.class_.product),
            selectinload(Order.payment),
        )
    )
    order = result.scalar_one_or_none()

    if order is None:
        return None

    # Critical: enforce ownership — never trust the LLM with this check
    if order.user_id != user.id:
        logger.warning(
            f"User {user.id} attempted to access order {order_number} belonging to user {order.user_id}"
        )
        return None  # Return None (not found) — don't leak existence

    return order


async def get_order_details(order_number: str, user: User, db: AsyncSession) -> dict:
    """Get details of an order belonging to the current user."""
    order = await _get_order_for_user(order_number, user, db)
    if order is None:
        return {"error": f"Order {order_number} not found or does not belong to your account."}
    return {"order": _serialize_order(order)}


async def track_order(order_number: str, user: User, db: AsyncSession) -> dict:
    """Get tracking information for an order."""
    order = await _get_order_for_user(order_number, user, db)
    if order is None:
        return {"error": f"Order {order_number} not found or does not belong to your account."}

    tracking_info = {
        "order_number": order.order_number,
        "status": order.status.value,
        "tracking_number": order.tracking_number,
        "estimated_delivery": order.estimated_delivery.isoformat() if order.estimated_delivery else None,
        "delivered_at": order.delivered_at.isoformat() if order.delivered_at else None,
        "created_at": order.created_at.isoformat(),
    }
    return {"tracking": tracking_info}


async def check_cancellation_eligibility(order_number: str, user: User, db: AsyncSession) -> dict:
    """Check whether an order can be cancelled."""
    order = await _get_order_for_user(order_number, user, db)
    if order is None:
        return {"error": f"Order {order_number} not found or does not belong to your account."}

    eligible_statuses = {OrderStatus.processing, OrderStatus.confirmed}
    is_eligible = order.status in eligible_statuses

    return {
        "order_number": order.order_number,
        "current_status": order.status.value,
        "eligible_for_cancellation": is_eligible,
        "reason": (
            "Order is eligible for cancellation."
            if is_eligible
            else f"Order cannot be cancelled because its current status is '{order.status.value}'."
        ),
    }


async def cancel_order(order_number: str, user: User, db: AsyncSession) -> dict:
    """
    Cancel an order (only if eligible and user owns it).
    This tool should only be called after user explicitly confirms.
    """
    order = await _get_order_for_user(order_number, user, db)
    if order is None:
        return {"error": f"Order {order_number} not found or does not belong to your account."}

    eligible_statuses = {OrderStatus.processing, OrderStatus.confirmed}
    if order.status not in eligible_statuses:
        return {
            "success": False,
            "error": f"Order {order_number} cannot be cancelled. Current status: {order.status.value}",
        }

    order.status = OrderStatus.cancelled
    order.updated_at = datetime.now(timezone.utc)

    # Update payment status if paid
    if order.payment and order.payment.payment_status == PaymentStatus.paid:
        order.payment.payment_status = PaymentStatus.refunded

    await db.commit()
    logger.info(f"Order {order_number} cancelled by user {user.id}")

    return {
        "success": True,
        "message": f"Order {order_number} has been successfully cancelled.",
        "order_number": order_number,
        "new_status": "cancelled",
    }


async def check_return_eligibility(order_number: str, user: User, db: AsyncSession) -> dict:
    """Check whether an order is eligible for a return."""
    order = await _get_order_for_user(order_number, user, db)
    if order is None:
        return {"error": f"Order {order_number} not found or does not belong to your account."}

    if order.status != OrderStatus.delivered:
        return {
            "order_number": order.order_number,
            "eligible_for_return": False,
            "reason": f"Only delivered orders can be returned. Current status: {order.status.value}",
        }

    if not order.delivered_at:
        return {
            "order_number": order.order_number,
            "eligible_for_return": False,
            "reason": "Delivery date not recorded. Please contact support.",
        }

    # Check return window
    days_since_delivery = (datetime.now(timezone.utc) - order.delivered_at).days
    within_window = days_since_delivery <= RETURN_WINDOW_DAYS

    # Check for existing return request
    existing_return = await db.execute(
        select(ReturnRequest).where(
            ReturnRequest.order_id == order.id,
            ReturnRequest.status.notin_([ReturnStatus.rejected]),
        )
    )
    has_existing_return = existing_return.scalar_one_or_none() is not None

    if has_existing_return:
        return {
            "order_number": order.order_number,
            "eligible_for_return": False,
            "reason": "A return request already exists for this order.",
        }

    return {
        "order_number": order.order_number,
        "eligible_for_return": within_window,
        "days_since_delivery": days_since_delivery,
        "return_window_days": RETURN_WINDOW_DAYS,
        "reason": (
            f"Order is within the {RETURN_WINDOW_DAYS}-day return window."
            if within_window
            else f"Return window has expired ({days_since_delivery} days since delivery, window is {RETURN_WINDOW_DAYS} days)."
        ),
    }


async def create_return_request(
    order_number: str,
    reason: str,
    user: User,
    db: AsyncSession,
) -> dict:
    """Create a return request for a delivered order."""
    # Re-check eligibility before creating
    eligibility = await check_return_eligibility(order_number, user, db)
    if "error" in eligibility:
        return eligibility
    if not eligibility.get("eligible_for_return"):
        return {"success": False, "error": eligibility.get("reason", "Not eligible for return.")}

    # Fetch order
    result = await db.execute(select(Order).where(Order.order_number == order_number))
    order = result.scalar_one_or_none()

    return_request = ReturnRequest(
        order_id=order.id,
        user_id=user.id,
        reason=reason,
        status=ReturnStatus.requested,
    )
    db.add(return_request)

    # Update order status
    order.status = OrderStatus.returned
    order.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(return_request)

    logger.info(f"Return request created for order {order_number} by user {user.id}")

    return {
        "success": True,
        "message": f"Return request for order {order_number} has been submitted successfully.",
        "return_id": return_request.id,
        "status": return_request.status.value,
        "reason": reason,
    }


async def check_refund_status(order_number: str, user: User, db: AsyncSession) -> dict:
    """Check the refund status for an order."""
    order = await _get_order_for_user(order_number, user, db)
    if order is None:
        return {"error": f"Order {order_number} not found or does not belong to your account."}

    if not order.payment:
        return {
            "order_number": order_number,
            "refund_status": "no_payment_found",
            "message": "No payment record found for this order.",
        }

    payment = order.payment
    refund_statuses = {PaymentStatus.refunded, PaymentStatus.partially_refunded}
    has_refund = payment.payment_status in refund_statuses

    return {
        "order_number": order_number,
        "order_status": order.status.value,
        "payment_method": payment.payment_method,
        "payment_status": payment.payment_status.value,
        "amount": float(payment.amount),
        "refund_initiated": has_refund,
        "message": (
            f"Your refund of ${payment.amount:.2f} to {payment.payment_method} has been processed."
            if has_refund
            else "No refund has been initiated for this order yet."
        ),
    }


async def create_support_ticket(
    subject: str,
    description: str,
    category: str,
    priority: str,
    user: User,
    db: AsyncSession,
    conversation_id: Optional[int] = None,
) -> dict:
    """Create a support ticket for the current user."""
    # Validate category and priority
    valid_categories = {e.value for e in TicketCategory}
    valid_priorities = {e.value for e in TicketPriority}

    # Map common variations
    cat = category.lower().replace(" ", "_").replace("-", "_")
    if cat == "return":
        cat = "return_"
    if cat not in valid_categories:
        cat = "other"

    pri = priority.lower()
    if pri not in valid_priorities:
        pri = "medium"

    # Generate ticket number
    count_result = await db.execute(select(SupportTicket))
    ticket_count = len(count_result.scalars().all())
    ticket_number = f"TKT-{str(ticket_count + 1001).zfill(4)}"

    ticket = SupportTicket(
        ticket_number=ticket_number,
        user_id=user.id,
        conversation_id=conversation_id,
        category=TicketCategory(cat),
        priority=TicketPriority(pri),
        status=TicketStatus.open,
        subject=subject,
        description=description,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)

    logger.info(f"Support ticket {ticket_number} created for user {user.id}")

    return {
        "success": True,
        "ticket_number": ticket.ticket_number,
        "ticket_id": ticket.id,
        "subject": ticket.subject,
        "priority": ticket.priority.value,
        "status": ticket.status.value,
        "message": f"Support ticket {ticket.ticket_number} has been created. Our team will contact you shortly.",
    }


async def search_knowledge_base(query: str) -> dict:
    """Search the knowledge base for policy information."""
    import asyncio
    from app.rag.retriever import get_retriever

    retriever = get_retriever()

    # Run synchronous ChromaDB/ONNX embedding in a thread to avoid greenlet conflict
    results = await asyncio.to_thread(retriever.search, query)

    if not results:
        return {
            "found": False,
            "message": "No relevant information found in the knowledge base.",
            "context": "",
            "citations": [],
        }

    context = retriever.format_context(results)
    citations = retriever.to_citations(results)

    return {
        "found": True,
        "context": context,
        "citations": citations,
    }


# Tool definitions for OpenAI function calling format
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_details",
            "description": "Get detailed information about a specific order belonging to the customer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string", "description": "The order number (e.g., ORD-1024)"},
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "track_order",
            "description": "Track the shipping/delivery status of an order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string", "description": "The order number to track"},
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_cancellation_eligibility",
            "description": "Check whether a specific order is eligible for cancellation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string"},
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_order",
            "description": "Cancel an eligible order. Only call this after the customer has explicitly confirmed they want to cancel.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string"},
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_return_eligibility",
            "description": "Check whether an order is eligible for return based on delivery date and return window.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string"},
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_return_request",
            "description": "Submit a return request for a delivered order. Requires the customer's reason for returning.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string"},
                    "reason": {"type": "string", "description": "Customer's reason for the return"},
                },
                "required": ["order_number", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_refund_status",
            "description": "Check the refund status for a cancelled or returned order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {"type": "string"},
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_support_ticket",
            "description": "Create a support ticket for issues that require human agent assistance.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject": {"type": "string", "description": "Brief subject of the issue"},
                    "description": {"type": "string", "description": "Detailed description of the issue"},
                    "category": {
                        "type": "string",
                        "enum": ["order", "delivery", "return_", "refund", "cancellation", "payment", "damaged_item", "wrong_item", "account", "other"],
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "urgent"],
                    },
                },
                "required": ["subject", "description", "category", "priority"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "Search the company knowledge base for policy information, FAQs, shipping info, return policies, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"},
                },
                "required": ["query"],
            },
        },
    },
]
