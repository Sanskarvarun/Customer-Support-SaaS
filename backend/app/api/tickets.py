from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.ticket import SupportTicket, TicketStatus
from app.schemas.tickets import CreateTicketRequest, TicketResponse
from app.services.auth_service import get_current_user
from app.ai.tools import create_support_ticket

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


@router.get("", response_model=list[TicketResponse])
async def list_my_tickets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all support tickets for the current user."""
    result = await db.execute(
        select(SupportTicket)
        .where(SupportTicket.user_id == current_user.id)
        .order_by(SupportTicket.created_at.desc())
    )
    tickets = result.scalars().all()
    return [_ticket_to_response(t) for t in tickets]


@router.get("/{ticket_number}", response_model=TicketResponse)
async def get_ticket(
    ticket_number: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific ticket — enforces ownership."""
    result = await db.execute(
        select(SupportTicket).where(SupportTicket.ticket_number == ticket_number)
    )
    ticket = result.scalar_one_or_none()

    if ticket is None or ticket.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return _ticket_to_response(ticket)


@router.post("", response_model=TicketResponse, status_code=201)
async def create_ticket(
    request: CreateTicketRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a support ticket directly (not via AI chat)."""
    result = await create_support_ticket(
        subject=request.subject,
        description=request.description,
        category=request.category,
        priority=request.priority,
        user=current_user,
        db=db,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create ticket"))

    # Fetch the created ticket
    ticket_result = await db.execute(
        select(SupportTicket).where(SupportTicket.id == result["ticket_id"])
    )
    ticket = ticket_result.scalar_one()
    return _ticket_to_response(ticket)


def _ticket_to_response(ticket: SupportTicket) -> TicketResponse:
    return TicketResponse(
        id=ticket.id,
        ticket_number=ticket.ticket_number,
        user_id=ticket.user_id,
        conversation_id=ticket.conversation_id,
        category=ticket.category.value,
        priority=ticket.priority.value,
        status=ticket.status.value,
        subject=ticket.subject,
        description=ticket.description,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )
