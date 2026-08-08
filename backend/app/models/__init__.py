# Import all models here so Alembic can discover them
from app.models.user import User, UserRole
from app.models.product import Product
from app.models.order import Order, OrderItem, Payment, OrderStatus, PaymentStatus
from app.models.conversation import Conversation, Message, ConversationStatus, MessageSender, SentimentLabel
from app.models.ticket import SupportTicket, TicketCategory, TicketPriority, TicketStatus
from app.models.return_request import ReturnRequest, ReturnStatus

__all__ = [
    "User", "UserRole",
    "Product",
    "Order", "OrderItem", "Payment", "OrderStatus", "PaymentStatus",
    "Conversation", "Message", "ConversationStatus", "MessageSender", "SentimentLabel",
    "SupportTicket", "TicketCategory", "TicketPriority", "TicketStatus",
    "ReturnRequest", "ReturnStatus",
]
