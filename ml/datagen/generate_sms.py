"""
FinanceAI - Synthetic transaction-SMS dataset generator
=======================================================

Why this exists
---------------
Our NLP models need thousands of LABELED examples. Labeling by hand is slow
and error-prone, so we generate messages from templates that copy the REAL
formats we collected (see ml/datasets/real/). Because this script inserts
every value itself, it knows exactly where each value sits in the text and
writes the labels automatically.

Each generated sample has:
  text          - the SMS message
  entities      - [start, end, LABEL] character spans  -> used to train NER (spaCy)
  txn_type      - expense / income / self_transfer      -> used by the classifier
  category      - Food, Transfer, Bills and Utilities ... -> used by the classifier
  fields        - the correct, normalized values (amount as a number, ISO date)
                  -> used to EVALUATE our extraction
  template_id / template_source - which format produced it (real_format or
                  synthetic_format), so the report can be honest about data origin.

Versions
--------
  v1 - the 10 templates built from real batch 1 (JazzCash + bank). 3000 samples.
  v2 - v1 + 6 templates from real batch 2 (Meezan Bank, Telenor) + "format
       mixing": dates, times, amounts and TID labels are randomly swapped
       between the formats seen in batches 1-2, so the model cannot memorize
       "this template always uses this date format". 4000 samples.
       Batch 3 (Easypaisa) is NOT used anywhere here: it is the test set.

Run (from the project root, with .venv active):
    python ml/datagen/generate_sms.py --version v2
    python ml/datagen/generate_sms.py --version v1      (re-creates the v1 data exactly)
Uses only the Python standard library.
"""
import argparse
import json
import random
import re
import string
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # .../FinanceAI
OUT_DIR = ROOT / "ml" / "datasets" / "synthetic"

# --------------------------------------------------------------------------
# 1. Vocabulary: names, merchants and their categories
# --------------------------------------------------------------------------
MALE_FIRST = ["MUHAMMAD", "ALI", "AHMED", "BILAL", "USMAN", "HAMZA", "ZEESHAN",
              "IMRAN", "KASHIF", "ASIF", "SHAHID", "RIZWAN", "TARIQ", "UMAR",
              "FAROOQ", "NAEEM", "ATIF", "IKRAM", "WAQAS", "FAHAD", "SAAD",
              "HASSAN", "HUSSAIN", "JUNAID", "ADNAN", "NOMAN", "SAJID", "AMIR",
              "IRFAN", "KHALID", "ABDUL", "GHULAM", "AMEER", "HAZOOR"]
MALE_LAST = ["KHAN", "AHMED", "IQBAL", "AKBAR", "SAEED", "MEHMOOD", "JAVED",
             "LATIF", "HAIDER", "AZIZ", "FAROOQ", "RAZA", "HUSSAIN", "ALI",
             "BUTT", "MALIK", "SHEIKH", "QURESHI", "ABBASI", "NAWAZ", "ASLAM",
             "ANWAR", "RAFIQ", "YOUSAF", "MUSTAFA", "REHMAN", "BAKHSH", "UMAR"]
FEMALE_FIRST = ["NADIA", "SAFIA", "AYESHA", "FATIMA", "SANA", "HINA", "MARIA",
                "SAIRA", "RABIA", "ZAINAB", "SAMINA", "KHADIJA"]
FEMALE_LAST = ["BIBI", "PARVEEN", "NOOR", "KHAN", "AHMED", "BATOOL", "IQBAL"]

# Merchant -> category. The classifier learns this mapping from the text.
MERCHANTS = {
    "Food": ["KFC", "McDonald's", "Savour Foods", "Hardee's", "Pizza Hut",
             "Domino's", "Foodpanda", "Cheezious", "Kababjees", "Ali Hotel",
             "Bundu Khan", "Gloria Jeans", "Chai Shai", "Tasty Bakers",
             "Butt Karahi", "Shah Ji Biryani"],
    "Shopping": ["DOST Shop", "Madina General Store", "Imtiaz Super Market",
                 "Al-Fatah", "Chase Up", "Daraz", "Khaadi", "Outfitters",
                 "Bata", "Gul Ahmed", "Al Rehman Kiryana", "Metro Cash & Carry"],
    "Transportation": ["Careem", "Bykea", "inDrive", "Yango", "PSO",
                       "Shell Petrol", "Total Parco", "Daewoo Express",
                       "Faisal Movers", "Attock Petroleum"],
    "Healthcare": ["D.Watson", "Servaid Pharmacy", "Fazal Din Pharma Plus",
                   "Chughtai Lab", "Shaukat Khanum Lab", "Clinix Pharmacy",
                   "Dr. Essa Lab", "Green Plus Pharmacy"],
    "Education": ["Coursera", "Udemy", "Allied School", "The Educators",
                  "Beaconhouse", "Liberty Books", "Readings Bookshop",
                  "Saeed Book Bank"],
    "Entertainment": ["Netflix", "Spotify", "Cinepax", "Nueplex Cinemas",
                      "Universal Cinemas", "Steam", "PlayStation Store",
                      "Joyland", "YouTube Premium"],
}
BILLERS = ["MEPCO", "LESCO", "K-Electric", "IESCO", "FESCO", "SNGPL", "SSGC",
           "PTCL", "Nayatel", "StormFiber", "Wateen", "WASA"]
NETWORKS = ["Jazz", "Zong", "Telenor", "Ufone"]

# --------------------------------------------------------------------------
# 2. Small helpers that produce realistic values
# --------------------------------------------------------------------------
def digits(n):
    return "".join(random.choice(string.digits) for _ in range(n))

def person_name():
    if random.random() < 0.2:
        parts = [random.choice(FEMALE_FIRST), random.choice(FEMALE_LAST)]
    else:
        parts = [random.choice(MALE_FIRST), random.choice(MALE_LAST)]
        if random.random() < 0.25:
            parts.insert(1, random.choice(MALE_FIRST))
    # Real data had one name in mixed case ("MUHAMMAD Mansha").
    if random.random() < 0.08:
        parts[-1] = parts[-1].title()
    return " ".join(parts)

def random_amount(low=20, high=50000):
    """Log-uniform: many small payments, fewer big ones (like real life)."""
    import math
    x = math.exp(random.uniform(math.log(low), math.log(high)))
    if x > 1000:
        return float(round(x, -2))            # 24,000 / 1,500
    if x > 100:
        return float(round(x, -1))            # 450 / 930
    return float(round(x))                    # 38 / 93

def random_datetime():
    start, end = datetime(2025, 1, 1), datetime(2026, 12, 15)   # no future dates
    return start + timedelta(seconds=random.randint(0, int((end - start).total_seconds())))

# Amount formats seen in the real messages
def amt_pkr(x):   return f"PKR {x:,.2f}"      # PKR 1,000.00
def amt_rsdot(x): return f"Rs. {int(x)}"      # Rs. 930
def amt_rs2(x):   return f"Rs {x:.2f}"        # Rs 450.00
def amt_rs1(x):   return f"Rs {x:.1f}"        # Rs 93.0

# Date/time formats seen in the real messages
def dt_mon(d):   return d.strftime("%d-%b-%Y"), d.strftime("%I:%M %p")   # 22-Nov-2026, 12:31 AM
def dt_iso(d):   return d.strftime("%Y-%m-%d"), d.strftime("%H:%M:%S")   # 2026-12-16, 11:20:45
def dt_slash(d): return d.strftime("%d/%m/%Y"), d.strftime("%H:%M:%S")   # 10/12/2026, 11:32:54

def iban():
    return "PK" + digits(2) + "".join(random.choice(string.ascii_uppercase) for _ in range(4)) + digits(16)

def phone():
    return "923" + digits(9)

def dt_mon24(d): return d.strftime("%d-%b-%Y"), d.strftime("%H:%M")      # 10-Dec-2026, 16:42 (Meezan)
def dt_dash(d):  return d.strftime("%d-%m-%Y"), d.strftime("%H:%M:%S")   # 17-12-2026 (Telenor)

def initial_name(full):
    """Meezan writes some names as initials: 'M.YOUSAF', 'K.'"""
    parts = full.split()
    if random.random() < 0.15:
        return parts[0][0] + "."
    return parts[0][0] + "." + parts[-1].upper()

BUSINESS_SUFFIX = ["TRADERS", "CATTLE FARM AND COMMISSION AGENT", "ENTERPRISES",
                   "GENERAL STORE", "AND SONS", "PETROLEUM SERVICES", "COTTON GINNERS"]

def business_name():
    return f"{random.choice(MALE_FIRST)} {random.choice(MALE_LAST)} {random.choice(BUSINESS_SUFFIX)}"

def letters(n):
    return "".join(random.choice(string.ascii_uppercase) for _ in range(n))

# --------------------------------------------------------------------------
# 3. Templates. Each one copies a REAL format, or is clearly marked synthetic.
#    {field} = a slot that gets filled. LABELS says which slots are entities.
# --------------------------------------------------------------------------
LABELS = {
    "amount": "AMOUNT", "person": "PERSON", "merchant": "MERCHANT",
    "date": "DATE", "time": "TIME", "account": "ACCOUNT", "txn_id": "TXN_ID",
    "channel": "CHANNEL", "fee": "FEE", "balance": "BALANCE",
}

TEMPLATES = [
    # ---- real formats (from ml/datasets/real/real_sms_batch1_anonymized.txt) ----
    dict(id="R1_bank_raast_sent", source="real_format", weight=10,
         pattern="Hey {user_first}, {amount} sent to {person} Raast ID ({account}) via {channel} from {own_account} at {date} at {time}. Txn ID: {txn_id}"),
    dict(id="R2_bank_1link_received", source="real_format", weight=12,
         pattern="Hey {user_first}, {amount} received from {person} ({account}) via {channel} on {date} at {time}. A/C: {own_account}. Trx ID: {txn_id}. Need Help: 051-111727264"),
    dict(id="R3_jc_raast_sent", source="real_format", weight=14,
         pattern="Dear {user_full}, an amount of {amount} has been successfully sent to {person} of IBAN No: {account} on {date} at {time}. TID:{txn_id} via {channel}"),
    dict(id="R4_jc_ibft_sent", source="real_format", weight=6,
         pattern="{amount} sent to {person}, A/C:  {account} on {date} at {time}. Fee: {fee},  TID:{txn_id} via {channel}"),
    dict(id="R5_jc_wallet_sent", source="real_format", weight=10,
         pattern="{amount} sent to {person}, A/C: {account}  on {date} at {time}. Fee: {fee}, TID:{txn_id} via {channel}"),
    dict(id="R6_jc_qr_paid", source="real_format", weight=25,
         pattern="{amount} paid to {merchant}, Till ID: {till} on {date} at {time}. Fee {fee}, TID: {txn_id} via {channel}."),
    dict(id="R7_jc_own_account", source="real_format", weight=6,
         pattern="{amount} paid via {channel}, A/C: {account} on {date}, {time}. Fee {fee}, Balance: {balance}. TID: {txn_id}. IBAN: {iban_mask}"),
    # ---- synthetic formats (no real example collected yet) ----
    dict(id="S1_jc_bill_paid", source="synthetic_format", weight=8,
         pattern="{amount} paid to {merchant} against Consumer ID: {account} on {date} at {time}. Fee: {fee}, TID:{txn_id} via {channel}"),
    dict(id="S2_jc_mobile_load", source="synthetic_format", weight=5,
         pattern="{amount} mobile load sent to {account} ({merchant}) on {date} at {time}. TID:{txn_id} via {channel}"),
    dict(id="S3_jc_wallet_received", source="synthetic_format", weight=4,
         pattern="{amount} received from {person}, A/C: {account} on {date} at {time}. TID:{txn_id} via {channel}"),
]


# ---- v2: templates copied from REAL batch 2 (Meezan Bank + Telenor) ----
TEMPLATES_V1 = TEMPLATES
TEMPLATES_V2 = TEMPLATES_V1 + [
    dict(id="M1_meezan_sent", source="real_format", weight=6,
         pattern="{amount} sent to {person} (MBL AC from your A/C {own_account} on {date} at {time} TID:{txn_id} UAN 021111331331"),
    dict(id="M2_meezan_raast_received", source="real_format", weight=8,
         pattern="{amount} received from {person} AC# xxxPYMT {account} as {channel} payment to your AC# {own_full} of MEEZAN BANK LIMITED on {date} at {time}"),
    dict(id="M3_meezan_wallet_sent", source="real_format", weight=6,
         pattern="{amount} sent to {person} JAZZ-xxxCASH from your A/C {own_account} on {date} at {time} Fee: {fee} TID:{txn_id} UAN 021111331331"),
    dict(id="M4_meezan_raast_sent", source="real_format", weight=6,
         pattern="{amount} sent to {person} {account} as {channel} payment from your AC# {own_account} of MEEZAN BANK LIMITED on {date} at {time} TID:{txn_id}."),
    dict(id="M5_meezan_received", source="real_format", weight=5,
         pattern="{amount} received from {party} (MBL {account}) to your A/C {own_account} on {date} at {time} TID:{txn_id}"),
    dict(id="T1_telenor_bundle", source="real_format", weight=4,
         pattern="{merchant} Bundle for Prepaid number {account} of {amount} has been purchased on {date} Fee: {fee} , TID: {txn_id}"),
]


def fill(template_id, user_full):
    """Return (values for the slots, txn_type, category) for one template."""
    d = random_datetime()
    v = {"user_full": user_full, "user_first": user_full.split()[0]}
    self_transfer = False

    if template_id == "R1_bank_raast_sent":
        a = random_amount(100, 50000)
        date, time = dt_mon(d)
        v.update(amount=amt_pkr(a), person=person_name(), account="**" + digits(4),
                 channel="Raast", own_account="**" + digits(4), txn_id=digits(9))
        txn_type, category = "expense", "Transfer"

    elif template_id == "R2_bank_1link_received":
        a = random_amount(100, 80000)
        date, time = dt_mon(d)
        self_transfer = random.random() < 0.35        # money from your own wallet
        v.update(amount=amt_pkr(a), person=user_full if self_transfer else person_name(),
                 account="**" + digits(4), channel="1Link",
                 own_account="**" + digits(4), txn_id=digits(9))
        txn_type, category = "income", "Income"

    elif template_id == "R3_jc_raast_sent":
        a = random_amount(20, 30000)
        date, time = dt_iso(d)
        v.update(amount=amt_rsdot(a), person=person_name(), account="****" + digits(4),
                 channel="RAAST", txn_id=digits(12))
        txn_type, category = "expense", "Transfer"

    elif template_id == "R4_jc_ibft_sent":
        a = random_amount(100, 50000)
        date, time = dt_slash(d)
        self_transfer = random.random() < 0.5         # real example was to own bank
        v.update(amount=amt_rs2(a), person=user_full if self_transfer else person_name(),
                 account=iban(), fee="Rs 0.00", channel="IBFT", txn_id=digits(12))
        txn_type, category = "expense", "Transfer"

    elif template_id == "R5_jc_wallet_sent":
        a = random_amount(20, 25000)
        date, time = dt_slash(d)
        v.update(amount=amt_rs2(a), person=person_name(), account="*******" + digits(4),
                 fee="Rs 0.00", channel="JazzCash", txn_id=digits(12))
        txn_type, category = "expense", "Transfer"

    elif template_id == "R6_jc_qr_paid":
        category = random.choice(list(MERCHANTS))
        a = random_amount(30, 15000)
        date, time = dt_slash(d)
        v.update(amount=amt_rs2(a), merchant=random.choice(MERCHANTS[category]),
                 till=digits(9), fee="0.00", channel="QR Code", txn_id=digits(12))
        txn_type = "expense"

    elif template_id == "R7_jc_own_account":
        a = random_amount(20, 20000)
        date, time = dt_slash(d)
        v.update(amount=amt_rs1(a), channel="JazzCash", account=phone(), fee="Rs 0.0",
                 balance=f"Rs {random.uniform(50, 60000):.2f}", txn_id=digits(12),
                 iban_mask="****" + digits(4))
        self_transfer = True
        txn_type, category = "expense", "Transfer"

    elif template_id == "S1_jc_bill_paid":
        a = random_amount(300, 30000)
        date, time = dt_slash(d)
        v.update(amount=amt_rs2(a), merchant=random.choice(BILLERS),
                 account="****" + digits(4), fee="Rs 0.00", channel="JazzCash",
                 txn_id=digits(12))
        txn_type, category = "expense", "Bills and Utilities"

    elif template_id == "S2_jc_mobile_load":
        a = random.choice([50.0, 100.0, 150.0, 200.0, 300.0, 500.0, 1000.0])
        date, time = dt_slash(d)
        v.update(amount=amt_rs2(a), account="03" + digits(2) + "xxxxxxx",
                 merchant=random.choice(NETWORKS), channel="JazzCash", txn_id=digits(12))
        txn_type, category = "expense", "Bills and Utilities"

    elif template_id == "S3_jc_wallet_received":
        a = random_amount(50, 50000)
        date, time = dt_slash(d)
        v.update(amount=amt_rs2(a), person=person_name(), account="*******" + digits(4),
                 channel="JazzCash", txn_id=digits(12))
        txn_type, category = "income", "Income"

    elif template_id == "M1_meezan_sent":
        a = random_amount(500, 200000)
        date, time = dt_mon24(d)
        self_transfer = random.random() < 0.2
        v.update(amount=amt_pkr(a), person=user_full if self_transfer else person_name(),
                 own_account="xxx" + digits(4), txn_id=digits(6))
        txn_type, category = "expense", "Transfer"

    elif template_id == "M2_meezan_raast_received":
        a = random_amount(500, 300000)
        date, time = dt_mon24(d)
        self_transfer = random.random() < 0.2
        v.update(amount=amt_pkr(a), person=initial_name(user_full if self_transfer else person_name()),
                 account="PK" + digits(2) + letters(4) + digits(5), channel="RAAST",
                 own_full="01" + digits(8))
        txn_type, category = "income", "Income"

    elif template_id == "M3_meezan_wallet_sent":
        a = random_amount(500, 50000)
        date, time = dt_mon24(d)
        self_transfer = random.random() < 0.35      # real data: owner -> own JazzCash
        v.update(amount=amt_pkr(a), person=user_full if self_transfer else person_name(),
                 own_account="xxx" + digits(4), fee="Rs.0", txn_id=digits(6))
        txn_type, category = "expense", "Transfer"

    elif template_id == "M4_meezan_raast_sent":
        a = random_amount(1000, 200000)
        date, time = dt_mon24(d)
        v.update(amount=amt_pkr(a), person=initial_name(person_name()),
                 account="PK" + digits(2) + letters(4) + "xx" + digits(3), channel="RAAST",
                 own_account="xxx" + digits(4), txn_id=digits(6))
        txn_type, category = "expense", "Transfer"

    elif template_id == "M5_meezan_received":
        a = random_amount(1000, 300000)
        date, time = dt_mon24(d)
        if random.random() < 0.25:
            v.update(party=business_name(), _party_label="MERCHANT")
        else:
            v.update(party=person_name(), _party_label="PERSON")
        v.update(amount=amt_pkr(a), account="ACxxx" + digits(4),
                 own_account="xxx" + digits(4), txn_id=digits(6))
        txn_type, category = "income", "Income"

    elif template_id == "T1_telenor_bundle":
        a = random.choice([100.0, 150.0, 250.0, 300.0, 500.0, 800.0, 1000.0, 1500.0, 2000.0])
        date, time = dt_dash(d)
        v.update(amount=amt_rs2(a), merchant=random.choice(NETWORKS),
                 account="03" + digits(2) + "xxxxxxx", fee="Rs 0.00", txn_id=digits(12))
        txn_type, category = "expense", "Bills and Utilities"

    else:
        raise ValueError(template_id)

    if self_transfer:
        txn_type, category = "self_transfer", "Self Transfer"

    v.update(date=date, time=time)
    truth = {
        "amount": a,
        "date": d.strftime("%Y-%m-%d"),
        "time": d.strftime("%H:%M:%S"),
        "counterparty": v.get("person") or v.get("merchant") or v.get("party"),
        "channel": v.get("channel"),
    }
    return v, txn_type, category, truth


# --------------------------------------------------------------------------
# 4. Render a template and record the exact character span of every entity
# --------------------------------------------------------------------------
_formatter = string.Formatter()

def render(pattern, values):
    text, entities = "", []
    for literal, field, _, _ in _formatter.parse(pattern):
        text += literal
        if field is None:
            continue
        value = str(values[field])
        start = len(text)
        text += value
        label = LABELS.get(field) or (values.get("_party_label") if field == "party" else None)
        if label:
            entities.append([start, len(text), label])
    return text, entities


# ---- v2 "format mixing": only formats already seen in real batches 1-2 ----
MIX_DATE_FMTS = ["%d-%b-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"]
MIX_TIME_FMTS = ["%I:%M %p", "%H:%M:%S", "%H:%M"]
MIX_AMOUNT_FNS = [amt_pkr, amt_rsdot, amt_rs2, amt_rs1]
MIX_TID_LABELS = ["TID:", "TID: ", "Txn ID: ", "Trx ID: "]

def augment(pattern, values, truth):
    d = datetime.strptime(f"{truth['date']} {truth['time'] or '00:00:00'}", "%Y-%m-%d %H:%M:%S")
    if random.random() < 0.35:
        values["date"] = d.strftime(random.choice(MIX_DATE_FMTS))
    if truth["time"] and random.random() < 0.30:
        values["time"] = d.strftime(random.choice(MIX_TIME_FMTS))
    if random.random() < 0.35:
        values["amount"] = random.choice(MIX_AMOUNT_FNS)(truth["amount"])
    if random.random() < 0.30:
        pattern = re.sub(r"(TID: ?|Txn ID: |Trx ID: )(?=\{txn_id\})",
                         lambda m: random.choice(MIX_TID_LABELS), pattern)
    return pattern


def generate(n, seed, version="v1"):
    random.seed(seed)
    templates = TEMPLATES_V1 if version == "v1" else TEMPLATES_V2
    weights = [t["weight"] for t in templates]
    samples = []
    for i in range(n):
        t = random.choices(templates, weights=weights)[0]
        user_full = person_name().upper()
        values, txn_type, category, truth = fill(t["id"], user_full)
        if "{time}" not in t["pattern"]:
            truth["time"] = None
        pattern = t["pattern"]
        if version == "v2":
            pattern = augment(pattern, values, truth)
        text, entities = render(pattern, values)
        if version == "v2" and random.random() < 0.05:   # some SMS arrive in ALL CAPS
            text = text.upper()

        # Safety check: every label must point at exactly the inserted value.
        for s, e, label in entities:
            assert text[s:e].strip() == text[s:e] and text[s:e], (t["id"], label)

        samples.append({
            "id": f"syn_{i:05d}",
            "text": text,
            "entities": entities,
            "txn_type": txn_type,
            "category": category,
            "fields": truth,
            "user_name": user_full,
            "template_id": t["id"],
            "template_source": t["source"],
        })
    return samples


def main():
    parser = argparse.ArgumentParser(description="Generate labeled synthetic SMS data.")
    parser.add_argument("--version", choices=["v1", "v2"], default="v2")
    parser.add_argument("--n", type=int, default=None, help="number of samples (default: v1=3000, v2=4000)")
    parser.add_argument("--seed", type=int, default=42, help="random seed (same seed = same dataset)")
    args = parser.parse_args()

    n = args.n or (3000 if args.version == "v1" else 4000)
    samples = generate(n, args.seed, args.version)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"sms_synthetic_{args.version}.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for s in samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    print(f"Saved {len(samples)} samples -> {out.relative_to(ROOT)}\n")
    for name, key in [("Templates", "template_id"), ("Transaction types", "txn_type"),
                      ("Categories", "category"), ("Data origin", "template_source")]:
        print(name + ":")
        for k, c in Counter(s[key] for s in samples).most_common():
            print(f"  {k:<26} {c}")
        print()

    ex = next(s for s in samples if s["template_id"] == "R6_jc_qr_paid")
    print("Example sample:")
    print("  text    :", ex["text"])
    for s, e, label in ex["entities"]:
        print(f"  {label:<9}: {ex['text'][s:e]!r}  (chars {s}-{e})")
    print("  category:", ex["category"], "| type:", ex["txn_type"])


if __name__ == "__main__":
    main()
