from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base



# class Category(Base):
#     __tablename__ = "categories"
#     __table_args__ = {"extend_existing": True}
#
#     id: Mapped[int] = mapped_column(primary_key=True, index=True)
#     name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
#     description: Mapped[str] = mapped_column(String(500), nullable=False, default="")
#     is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

# tymczasow inne tabeli
# class Event(Base):
#     __tablename__ = "events"
#     __table_args__ = {"extend_existing": True}
#
#     id: Mapped[int] = mapped_column(primary_key=True)
#     title: Mapped[str] = mapped_column(String(255), nullable=False)
#     status: Mapped[str] = mapped_column(String(30), nullable=False, default="published")
#     visibility: Mapped[str] = mapped_column(String(30), nullable=False, default="public")
#     start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
#     end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
#     location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
#     category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id"), nullable=True)
#     organizer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)


class Registration(Base):
    __tablename__ = "registrations"
    __table_args__ = {"extend_existing": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="confirmed")


#nasza tabela
class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("idx_notif_user_read_date", "user_id", "is_read", "created_at"),
        Index(
            "uq_reminder_per_user_event",
            "user_id",
            "event_id",
            unique=True,
            postgresql_where=text("type = 'reminder' AND event_id IS NOT NULL"),
            sqlite_where=text("type = 'reminder' AND event_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def mark_as_read(self) -> None:
        self.is_read = True