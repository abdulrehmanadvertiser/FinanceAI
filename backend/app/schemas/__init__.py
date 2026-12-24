"""Pydantic schemas: the exact shape of data going in and out of the API.
FastAPI uses them to validate requests and to build the /docs page."""
from datetime import date, datetime, time
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Direction = Literal["debit", "credit"]


class MeIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120,
                      description="Your name as banks write it. Several spellings: separate with commas.",
                      examples=["ABDUR REHMAN, ABDUL REHMAN"])


class MeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class SmsIn(BaseModel):
    text: str = Field(..., min_length=5, max_length=2000,
                      examples=["Rs 100.00 paid to DOST Shop, Till ID: 984774007 on 08/12/2026 at 19:36:50. "
                                "Fee 0.00, TID: 412870150287 via QR Code."])


class BulkSmsIn(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=500)


class ParsedSms(BaseModel):
    amount: Optional[float]
    currency: str
    direction: Direction
    date: Optional[str]
    time: Optional[str]
    txn_ref: Optional[str]
    channel: Optional[str]
    fee: Optional[float]
    balance: Optional[float]
    counterparty: Optional[str]
    counterparty_type: Optional[str]
    category: str
    category_confidence: Optional[float]
    category_source: str
    sources: dict[str, str]
    raw_text: str
    ner_available: bool


class ManualTransactionIn(BaseModel):
    amount: float = Field(..., gt=0)
    direction: Direction
    txn_date: date
    txn_time: Optional[time] = None
    category: str
    counterparty: Optional[str] = Field(None, max_length=200)
    note: Optional[str] = Field(None, max_length=300)


class TransactionUpdate(BaseModel):
    category: Optional[str] = None
    counterparty: Optional[str] = Field(None, max_length=200)
    note: Optional[str] = Field(None, max_length=300)


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    amount: float
    currency: str
    direction: Direction
    txn_date: Optional[date]
    txn_time: Optional[time]
    counterparty: Optional[str]
    counterparty_type: Optional[str]
    channel: Optional[str]
    fee: Optional[float]
    balance: Optional[float]
    txn_ref: Optional[str]
    category: str
    category_confidence: Optional[float]
    category_source: str
    source: str
    raw_text: Optional[str]
    note: Optional[str]
    created_at: datetime


class SaveResult(BaseModel):
    duplicate: bool
    transaction: Optional[TransactionOut] = None
    error: Optional[str] = None
    text: Optional[str] = None


class BulkResult(BaseModel):
    saved: int
    duplicates: int
    failed: int
    results: list[SaveResult]
