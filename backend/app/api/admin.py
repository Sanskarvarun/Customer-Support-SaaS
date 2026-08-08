from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, cast, Date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import Optional
from datetime import datetime, timedelta, timezone

from app.db.session import get_db
from app.models.user import User
from app.models.conversation import Conversation, Message, ConversationStatus
from app.models.ticket import SupportTicket, TicketStatus
from app.schemas.tickets import TicketResponse, UpdateTicketStatusRequest
from app.schemas.chat import ConversationResponse, MessageResponse
from app.services.auth_service import get_current_admin

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/analytics")
async def get_analytics(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Get dashboard analytics metrics."""
    # Total conversations
    total_convs = await db.scalar(select(func.count(Conversation.id)))

    # Resolved conversations
    resolved = await db.scalar(
        select(func.count(Conversation.id)).where(Conversation.status == ConversationStatus.resolved)
    )

    # Escalated conversations
    escalated = await db.scalar(
        select(func.count(Conversation.id)).where(Conversation.status == ConversationStatus.escalated)
    )

    # Open tickets
    open_tickets = await db.scalar(
        select(func.count(SupportTicket.id)).where(SupportTicket.status == TicketStatus.open)
    )

    # Total tickets
    total_tickets = await db.scalar(select(func.count(SupportTicket.id)))

    # Resolution rate
    resolution_rate = round((resolved / total_convs * 100) if total_convs > 0 else 0, 1)

    # Conversations over last 30 days (daily)
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    daily_convs_result = await db.execute(
        select(
            cast(Conversation.created_at, Date).label("day"),
            func.count(Conversation.id).label("count"),
        )
        .where(Conversation.created_at >= thirty_days_ago)
        .group_by(cast(Conversation.created_at, Date))
        .order_by(cast(Conversation.created_at, Date))
    )
    daily_convs = [
        {"date": row.day.strftime("%Y-%m-%d"), "count": row.count}
        for row in daily_convs_result
    ]

    # Ticket categories distribution
    cat_result = await db.execute(
        select(SupportTicket.category, func.count(SupportTicket.id).label("count"))
        .group_by(SupportTicket.category)
    )
    categories = [{"category": row.category.value, "count": row.count} for row in cat_result]

    # Sentiment distribution (from messages)
    from app.models.conversation import Message, SentimentLabel
    sentiment_result = await db.execute(
        select(Message.sentiment, func.count(Message.id).label("count"))
        .where(Message.sentiment.isnot(None))
        .group_by(Message.sentiment)
    )
    sentiments = [
        {"sentiment": row.sentiment.value if row.sentiment else "unknown", "count": row.count}
        for row in sentiment_result
    ]

    # Ticket priority distribution
    priority_result = await db.execute(
        select(SupportTicket.priority, func.count(SupportTicket.id).label("count"))
        .group_by(SupportTicket.priority)
    )
    priorities = [{"priority": row.priority.value, "count": row.count} for row in priority_result]

    return {
        "summary": {
            "total_conversations": total_convs or 0,
            "ai_resolved": resolved or 0,
            "escalated": escalated or 0,
            "open_tickets": open_tickets or 0,
            "total_tickets": total_tickets or 0,
            "resolution_rate": resolution_rate,
        },
        "conversations_over_time": daily_convs,
        "ticket_categories": categories,
        "sentiment_distribution": sentiments,
        "ticket_priorities": priorities,
    }


@router.get("/conversations")
async def list_all_conversations(
    status: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    sentiment: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """List all conversations with optional filters."""
    query = (
        select(Conversation)
        .options(
            selectinload(Conversation.user),
            selectinload(Conversation.messages),
        )
        .order_by(Conversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
    )

    if status:
        try:
            query = query.where(Conversation.status == ConversationStatus(status))
        except ValueError:
            pass

    result = await db.execute(query)
    conversations = result.scalars().all()

    output = []
    for conv in conversations:
        # Get primary category and sentiment from messages
        msgs = conv.messages or []
        user_msgs = [m for m in msgs if m.sender.value == "user"]
        primary_category = user_msgs[-1].category if user_msgs else None
        primary_sentiment = user_msgs[-1].sentiment.value if user_msgs and user_msgs[-1].sentiment else None

        output.append({
            "id": conv.id,
            "title": conv.title,
            "status": conv.status.value,
            "customer_name": conv.user.name if conv.user else "Unknown",
            "customer_email": conv.user.email if conv.user else "",
            "category": primary_category,
            "sentiment": primary_sentiment,
            "message_count": len(msgs),
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
        })

    return output


@router.get("/conversations/{conversation_id}/messages")
async def admin_get_messages(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .options(selectinload(Conversation.messages), selectinload(Conversation.user))
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {
        "conversation": {
            "id": conv.id,
            "title": conv.title,
            "status": conv.status.value,
            "customer_name": conv.user.name if conv.user else "Unknown",
        },
        "messages": [
            {
                "id": m.id,
                "sender": m.sender.value,
                "content": m.content,
                "category": m.category,
                "sentiment": m.sentiment.value if m.sentiment else None,
                "created_at": m.created_at.isoformat(),
            }
            for m in conv.messages
        ],
    }


@router.get("/tickets")
async def list_all_tickets(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    query = (
        select(SupportTicket)
        .options(selectinload(SupportTicket.user))
        .order_by(SupportTicket.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    if status:
        try:
            query = query.where(SupportTicket.status == TicketStatus(status))
        except ValueError:
            pass

    result = await db.execute(query)
    tickets = result.scalars().all()

    return [
        {
            "id": t.id,
            "ticket_number": t.ticket_number,
            "customer_name": t.user.name if t.user else "Unknown",
            "customer_email": t.user.email if t.user else "",
            "subject": t.subject,
            "category": t.category.value,
            "priority": t.priority.value,
            "status": t.status.value,
            "created_at": t.created_at.isoformat(),
            "updated_at": t.updated_at.isoformat(),
        }
        for t in tickets
    ]


@router.patch("/tickets/{ticket_number}/status")
async def update_ticket_status(
    ticket_number: str,
    request: UpdateTicketStatusRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    result = await db.execute(
        select(SupportTicket).where(SupportTicket.ticket_number == ticket_number)
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    try:
        ticket.status = TicketStatus(request.status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {request.status}")

    ticket.updated_at = datetime.now(timezone.utc)
    await db.commit()

    return {"ticket_number": ticket.ticket_number, "new_status": ticket.status.value}
