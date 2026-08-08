import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.conversation import Conversation, Message, MessageSender, ConversationStatus, SentimentLabel
from app.schemas.chat import ChatRequest, ChatResponse, ConversationResponse, MessageResponse, CitationSource
from app.services.auth_service import get_current_user
from app.ai.agent import run_agent, classify_message

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])


async def _get_or_create_conversation(
    conversation_id: Optional[int],
    user: User,
    db: AsyncSession,
) -> Conversation:
    """Get an existing conversation or create a new one."""
    if conversation_id:
        result = await db.execute(
            select(Conversation)
            .where(Conversation.id == conversation_id, Conversation.user_id == user.id)
            .options(selectinload(Conversation.messages))
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation, list(conversation.messages)

    # Create new conversation
    conversation = Conversation(
        user_id=user.id,
        title="New Conversation",
        status=ConversationStatus.active,
    )
    db.add(conversation)
    await db.flush()  # Get ID without committing
    # Use empty list directly - do NOT access .messages attribute which triggers lazy load
    return conversation, []


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        # Get or create conversation — returns (conversation, existing_messages)
        conversation, history = await _get_or_create_conversation(
            request.conversation_id, current_user, db
        )

        # Classify the user message
        classification = await classify_message(request.message)

        # Save user message
        sentiment_str = classification.get("sentiment", "neutral")
        try:
            sentiment = SentimentLabel(sentiment_str)
        except ValueError:
            sentiment = SentimentLabel.neutral

        user_msg = Message(
            conversation_id=conversation.id,
            sender=MessageSender.user,
            content=request.message,
            category=classification.get("category"),
            sentiment=sentiment,
        )
        db.add(user_msg)
        await db.flush()

        # Auto-title conversation based on first message
        if not history:
            title = request.message[:60].strip()
            if len(request.message) > 60:
                title += "..."
            conversation.title = title

        # Run AI agent with history (avoids touching .messages relationship)
        ai_response, citations = await run_agent(
            user_message=request.message,
            history=history,
            user=current_user,
            db=db,
            conversation_id=conversation.id,
        )

        # Determine if conversation should be escalated
        if classification.get("sentiment") in ["angry"] and classification.get("priority") == "urgent":
            conversation.status = ConversationStatus.escalated

        # Save assistant message
        assistant_msg = Message(
            conversation_id=conversation.id,
            sender=MessageSender.assistant,
            content=ai_response,
            category=classification.get("category"),
        )
        db.add(assistant_msg)

        # Update conversation timestamp
        conversation.updated_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(assistant_msg)

        return ChatResponse(
            message=ai_response,
            conversation_id=conversation.id,
            message_id=assistant_msg.id,
            category=classification.get("category"),
            sentiment=classification.get("sentiment"),
            citations=[CitationSource(**c) for c in citations] if citations else None,
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback as _tb
        logger.error(f"Chat error for user {current_user.id}: {e}\n{_tb.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error: {str(e)}",
        )


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .options(selectinload(Conversation.messages))
        .order_by(Conversation.updated_at.desc())
        .limit(50)
    )
    conversations = result.scalars().all()

    responses = []
    for conv in conversations:
        resp = ConversationResponse(
            id=conv.id,
            title=conv.title,
            status=conv.status.value,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=len(conv.messages),
        )
        responses.append(resp)
    return responses


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .options(selectinload(Conversation.messages))
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return [
        MessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            sender=msg.sender.value,
            content=msg.content,
            category=msg.category,
            sentiment=msg.sentiment.value if msg.sentiment else None,
            created_at=msg.created_at,
        )
        for msg in conversation.messages
    ]
