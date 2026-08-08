"""
AI Agent — orchestrates LLM calls, tool execution, RAG, and conversation flow.
"""
import json
import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.conversation import Message, MessageSender, SentimentLabel, ConversationStatus
from app.ai.llm_provider import llm
from app.ai.prompts import SYSTEM_PROMPT, CLASSIFICATION_PROMPT
from app.ai.tools import (
    TOOL_DEFINITIONS,
    get_order_details,
    track_order,
    check_cancellation_eligibility,
    cancel_order,
    check_return_eligibility,
    create_return_request,
    check_refund_status,
    create_support_ticket,
    search_knowledge_base,
)

logger = logging.getLogger(__name__)

MAX_CONTEXT_MESSAGES = 20
MAX_TOOL_ITERATIONS = 5


async def classify_message(content: str) -> dict:
    """Classify a message for category, sentiment, and priority."""
    try:
        prompt = CLASSIFICATION_PROMPT.format(message=content[:1000])
        response = await llm().chat(
            messages=[{"role": "user", "content": prompt}],
        )
        result = json.loads(response.content.strip().strip("```json").strip("```").strip())
        return result
    except Exception as e:
        logger.warning(f"Classification failed: {e}")
        return {"category": "other", "sentiment": "neutral", "priority": "medium"}


async def dispatch_tool(
    tool_name: str,
    arguments: dict,
    user: User,
    db: AsyncSession,
    conversation_id: Optional[int] = None,
) -> dict:
    """Execute a tool by name and return its result."""
    logger.info(f"Dispatching tool: {tool_name} with args: {list(arguments.keys())}")

    try:
        if tool_name == "get_order_details":
            return await get_order_details(arguments["order_number"], user, db)

        elif tool_name == "track_order":
            return await track_order(arguments["order_number"], user, db)

        elif tool_name == "check_cancellation_eligibility":
            return await check_cancellation_eligibility(arguments["order_number"], user, db)

        elif tool_name == "cancel_order":
            return await cancel_order(arguments["order_number"], user, db)

        elif tool_name == "check_return_eligibility":
            return await check_return_eligibility(arguments["order_number"], user, db)

        elif tool_name == "create_return_request":
            return await create_return_request(
                arguments["order_number"],
                arguments["reason"],
                user,
                db,
            )

        elif tool_name == "check_refund_status":
            return await check_refund_status(arguments["order_number"], user, db)

        elif tool_name == "create_support_ticket":
            return await create_support_ticket(
                subject=arguments["subject"],
                description=arguments["description"],
                category=arguments.get("category", "other"),
                priority=arguments.get("priority", "medium"),
                user=user,
                db=db,
                conversation_id=conversation_id,
            )

        elif tool_name == "search_knowledge_base":
            return await search_knowledge_base(arguments["query"])

        else:
            logger.warning(f"Unknown tool requested: {tool_name}")
            return {"error": f"Unknown tool: {tool_name}"}

    except Exception as e:
        logger.error(f"Tool {tool_name} failed: {e}")
        return {"error": f"Tool execution failed: {str(e)}"}


async def run_agent(
    user_message: str,
    history: list,
    user: User,
    db: AsyncSession,
    conversation_id: Optional[int] = None,
) -> tuple[str, list[dict]]:
    """
    Run the AI agent for a user message.
    Returns (response_text, citations).
    Uses agentic loop with tool calling.

    Args:
        user_message: The current user message
        history: List of previous Message objects for context
        user: The current authenticated user
        db: Async database session
        conversation_id: ID of the current conversation (for tool use)
    """
    # Build conversation context from history (last N messages)
    recent = history[-MAX_CONTEXT_MESSAGES:] if history else []

    messages = []
    for msg in recent:
        if msg.sender == MessageSender.user:
            messages.append({"role": "user", "content": msg.content})
        elif msg.sender == MessageSender.assistant:
            messages.append({"role": "assistant", "content": msg.content})

    # Add current user message
    messages.append({"role": "user", "content": user_message})

    citations: list[dict] = []
    iteration = 0

    # Agentic tool-calling loop
    while iteration < MAX_TOOL_ITERATIONS:
        iteration += 1

        response = await llm().chat(
            messages=messages,
            tools=TOOL_DEFINITIONS,
            system=SYSTEM_PROMPT,
        )

        # No tool calls — final answer
        if not response.tool_calls:
            return response.content, citations

        # Build assistant message with tool_calls included (required by OpenAI/Gemini)
        assistant_msg: dict = {
            "role": "assistant",
            "content": response.content or "",
        }
        # Include raw tool_calls if we have them (needed for the API history)
        if response.raw_tool_calls:
            assistant_msg["tool_calls"] = response.raw_tool_calls
        messages.append(assistant_msg)

        for tool_call in response.tool_calls:
            tool_result = await dispatch_tool(
                tool_name=tool_call["name"],
                arguments=tool_call["arguments"],
                user=user,
                db=db,
                conversation_id=conversation_id,
            )

            # Collect citations from knowledge base searches
            if tool_call["name"] == "search_knowledge_base" and tool_result.get("found"):
                citations.extend(tool_result.get("citations", []))

            # Add tool result to message history
            result_content = json.dumps(tool_result)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": result_content,
            })

    # Fallback if max iterations reached
    return "I encountered an issue processing your request. Please try again or contact our support team.", []
