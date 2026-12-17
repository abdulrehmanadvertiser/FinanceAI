"""
Rule-based (regular expression) information extraction for transaction SMS.

v1: patterns written from real batch 1 (JazzCash + bank).
v2: + what real batch 2 taught us (Meezan "as RAAST payment", dd-mm-yyyy dates,
    "purchased"). Nothing was added from batch 3 (Easypaisa) - that is the test set.

Regex is the right tool for fields with a FIXED SHAPE: amounts, dates, times,
transaction IDs, channels, fees and balances. Names of people and merchants
have no fixed shape, so they are left to the spaCy NER model (next stage).
"""
import re
from dataclasses import dataclass, asdict
from typing import Optional

from .preprocess import (normalize_text, parse_amount, parse_date,
                         parse_time, normalize_channel)

# ---- building blocks --------------------------------------------------------
NUM = r"\d[\d,]*(?:\.\d+)?"          # 1,000.00 | 930 | 93.0
CUR = r"(?:PKR|Rs\.?)"               # PKR | Rs. | Rs

# ---- patterns ---------------------------------------------------------------
RE_AMOUNT  = re.compile(rf"\b{CUR}\s?{NUM}", re.I)
RE_FEE     = re.compile(rf"\bFee:?\s*(?:{CUR}\s?)?{NUM}", re.I)
RE_BALANCE = re.compile(rf"\bBalance:?\s*{CUR}\s?{NUM}", re.I)
RE_DATE    = re.compile(r"\b(\d{1,2}-[A-Za-z]{3}-\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}"
                        r"|\d{1,2}-\d{1,2}-\d{4})\b")          # v2: 17-12-2026 (batch 2)
RE_TIME    = re.compile(r"\b(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[AaPp][Mm])?)\b")
RE_TXN_ID  = re.compile(r"\b(?:TID|Txn\s?ID|Trx\s?ID)\s*:\s*(\d+)", re.I)
RE_CHANNEL = re.compile(r"\bvia\s+(Raast|1Link|IBFT|JazzCash|QR\s?Code)\b", re.I)
RE_CHANNEL_AS = re.compile(r"\bas\s+(Raast|1Link|IBFT)\s+payment\b", re.I)   # v2: Meezan
RE_CREDIT  = re.compile(r"\b(received|credited|deposited)\b", re.I)
RE_DEBIT   = re.compile(r"\b(sent|paid|debited|transferred|purchased)\b", re.I)  # v2: +purchased


@dataclass
class Extraction:
    amount: Optional[float] = None
    currency: str = "PKR"
    date: Optional[str] = None        # YYYY-MM-DD
    time: Optional[str] = None        # HH:MM:SS
    txn_id: Optional[str] = None
    channel: Optional[str] = None
    direction: Optional[str] = None   # debit (money out) / credit (money in)
    fee: Optional[float] = None
    balance: Optional[float] = None

    def to_dict(self):
        return asdict(self)


def extract(text: str) -> Extraction:
    text = normalize_text(text)
    out = Extraction()

    # Fee and Balance also look like "Rs 0.00", so find them FIRST and make
    # sure the main amount is not taken from inside them.
    fee = RE_FEE.search(text)
    bal = RE_BALANCE.search(text)
    blocked = [m.span() for m in (fee, bal) if m]
    if fee:
        out.fee = parse_amount(fee.group())
    if bal:
        out.balance = parse_amount(bal.group())

    # Main amount = first currency amount that is not a fee or balance.
    for m in RE_AMOUNT.finditer(text):
        if not any(s <= m.start() < e for s, e in blocked):
            out.amount = parse_amount(m.group())
            break

    if (m := RE_DATE.search(text)):
        out.date = parse_date(m.group(1))
    if (m := RE_TIME.search(text)):
        out.time = parse_time(m.group(1))
    if (m := RE_TXN_ID.search(text)):
        out.txn_id = m.group(1)

    # The channel is the LAST "via X" (e.g. "...via Raast from **2130" has one,
    # "...paid via JazzCash, A/C" has one; we take the last to be safe).
    channels = RE_CHANNEL.findall(text) or RE_CHANNEL_AS.findall(text)
    if channels:
        out.channel = normalize_channel(channels[-1])

    if RE_CREDIT.search(text):
        out.direction = "credit"
    elif RE_DEBIT.search(text):
        out.direction = "debit"
    return out


if __name__ == "__main__":
    demo = ("Dear AHMED RAZA, an amount of Rs. 100 has been successfully sent to "
            "HAMZA IQBAL of IBAN No: ****5820 on 2026-12-16 at 11:20:45. "
            "TID:412870563921 via RAAST")
    print(demo)
    for k, v in extract(demo).to_dict().items():
        print(f"  {k:<9} {v}")
