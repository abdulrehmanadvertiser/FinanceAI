"""
Text preprocessing / normalization for transaction SMS.

Real messages write the same thing in different ways:
    amounts : "PKR 1,000.00" | "Rs. 100" | "Rs 93.0"
    dates   : "22-Nov-2026"  | "2026-12-16" | "10/12/2026"
    times   : "12:31 AM"     | "11:20:45"
These helpers turn every variant into ONE standard form, so the rest of the
system (database, reports, the assistant) never has to care about the format.
"""
import re
from datetime import datetime
from typing import Optional


def normalize_text(text: str) -> str:
    """Collapse repeated spaces/newlines (real SMS had 'A/C:  PK..' with 2 spaces)."""
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def parse_amount(raw: str) -> Optional[float]:
    """'PKR 1,000.00' -> 1000.0 ; 'Rs. 930' -> 930.0 ; 'Rs 93.0' -> 93.0"""
    m = re.search(r"\d[\d,]*(?:\.\d+)?", raw)
    if not m:
        return None
    return float(m.group().replace(",", ""))


# Pakistani messages use DAY first (10/12/2026 = 10 December), never month first.
DATE_FORMATS = ["%d-%b-%Y", "%Y-%m-%d", "%d/%m/%Y",
                "%d-%m-%Y"]          # v2: seen in real batch 2 (Telenor: 17-12-2026)

def parse_date(raw: str) -> Optional[str]:
    """Any supported date format -> ISO 'YYYY-MM-DD'."""
    raw = raw.strip().rstrip(".,")
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


TIME_FORMATS = ["%I:%M %p", "%I:%M%p", "%H:%M:%S", "%H:%M"]

def parse_time(raw: str) -> Optional[str]:
    """'12:31 AM' -> '00:31:00' ; '11:20:45' -> '11:20:45' (24-hour clock)."""
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(raw.strip().upper(), fmt).strftime("%H:%M:%S")
        except ValueError:
            continue
    return None


CHANNELS = {"raast": "RAAST", "1link": "1LINK", "ibft": "IBFT",
            "jazzcash": "JAZZCASH", "qr code": "QR", "qrcode": "QR"}

def normalize_channel(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    return CHANNELS.get(raw.strip().rstrip(".,").lower())
