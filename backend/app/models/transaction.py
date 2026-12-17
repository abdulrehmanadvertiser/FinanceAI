from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import Date, DateTime, Float, ForeignKey, String, Text, Time, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


class Transaction(Base):
    """One money movement, extracted from an SMS or entered by hand."""
    __tablename__ = "transactions"
    # The same SMS must never be stored twice (real data had duplicates).
    __table_args__ = (UniqueConstraint("user_id", "dedupe_key", name="uq_user_dedupe"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    # what happened
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(3), default="PKR")
    direction: Mapped[str] = mapped_column(String(6))                 # debit | credit
    txn_date: Mapped[Optional[date]] = mapped_column(Date, index=True)
    txn_time: Mapped[Optional[time]] = mapped_column(Time)
    counterparty: Mapped[Optional[str]] = mapped_column(String(200))
    counterparty_type: Mapped[Optional[str]] = mapped_column(String(10))  # person | merchant
    channel: Mapped[Optional[str]] = mapped_column(String(20))
    fee: Mapped[Optional[float]] = mapped_column(Float)
    balance: Mapped[Optional[float]] = mapped_column(Float)
    txn_ref: Mapped[Optional[str]] = mapped_column(String(40))        # TID from the bank

    # how it was classified
    category: Mapped[str] = mapped_column(String(40), index=True)
    category_confidence: Mapped[Optional[float]] = mapped_column(Float)
    category_source: Mapped[str] = mapped_column(String(10), default="model")   # model | rule | user

    # where it came from
    source: Mapped[str] = mapped_column(String(10), default="sms")    # sms | manual
    raw_text: Mapped[Optional[str]] = mapped_column(Text)
    note: Mapped[Optional[str]] = mapped_column(String(300))
    dedupe_key: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="transactions")
