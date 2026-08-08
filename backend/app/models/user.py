import enum
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class UserRole(str, enum.Enum):
    customer = "customer"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), default=UserRole.customer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    orders: Mapped[list["Order"]] = relationship("Order", back_populates="user")  # noqa: F821
    conversations: Mapped[list["Conversation"]] = relationship("Conversation", back_populates="user")  # noqa: F821
    support_tickets: Mapped[list["SupportTicket"]] = relationship("SupportTicket", back_populates="user")  # noqa: F821
    return_requests: Mapped[list["ReturnRequest"]] = relationship("ReturnRequest", back_populates="user")  # noqa: F821
