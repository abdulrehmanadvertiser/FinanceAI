# 2. Datasets

![Datasets](figures/fig7_datasets.png)

*Figure 2 – Synthetic training data by category (left) and real test messages by source (right).*

## 2.1 Real messages (test only)

Transaction SMS from the team's own phones and, with permission, from a friend. They are used **only for testing**.

| Batch | Source | Messages | Formats | Role |
|---|---|---|---|---|
| 1 | JazzCash wallet + a bank account | 20 | 7 (Raast, 1Link, IBFT, wallet, QR, own-account) | Basis of the first templates; test |
| 2 | Meezan Bank + one Telenor bundle | 23 | 6 | Unseen test for v1; basis of templates in v2 |
| 3 | Easypaisa (Raast, ATM, debit card) | 7 | 3 | **Never used for any template** – final unseen test |

**Anonymisation.** Every name, phone number, account number, IBAN and transaction ID was replaced by an invented value,
keeping the same length and pattern. Amounts, dates, times and the wording of the message were kept, because those are
what the models must learn. The same real person received the same fake name in every batch (one transfer appears in
both batch 1 and batch 3, seen from the sender and the receiver). Duplicates caused by WhatsApp forwarding were removed
and a message split over three lines was joined.

**Hand labels** (`ml/datasets/real/`):

| File | Content |
|---|---|
| `real_sms_batchN_gold.jsonl` | Correct values: amount, date, time, TID, channel, direction, balance |
| `real_sms_batchN_ner_gold.jsonl` | Character spans for 10 entity types |
| `real_categories_gold.jsonl` | Category from text alone and final category after the self-transfer rule |

## 2.2 Synthetic messages (training)

Labelling thousands of messages by hand was not feasible, so `ml/datagen/generate_sms.py` writes messages from
**templates copied from the real formats** and fills them with random names, merchants, amounts, dates and IDs.
Because the program inserts every value itself, it records each value's exact character position — the NER labels —
and the category, with no manual work. A fixed random seed makes every dataset exactly reproducible.

| Version | Templates | Messages | Extra |
|---|---|---|---|
| v1 | 7 from batch 1 + 3 invented (bills, mobile load, wallet received) | 3,000 | – |
| v2 | v1 + 6 from batch 2 (Meezan, Telenor) | 4,000 | **Format mixing**: dates, times, amounts and TID labels randomly swapped between formats seen in batches 1–2; 5% in capitals |

Every sample stores `template_source` (`real_format` / `synthetic_format`) so the origin of the data is always known:
in v2, 3,468 messages follow real formats and 532 follow invented ones.

**Entity labels (10):** AMOUNT, PERSON, MERCHANT, DATE, TIME, ACCOUNT, TXN_ID, CHANNEL, FEE, BALANCE.
**Categories (12):** Food, Transportation, Shopping, Healthcare, Education, Bills and Utilities, Entertainment,
Cash Withdrawal, Transfer, Self Transfer, Income, Other.

Merchant → category lists (e.g. KFC → Food, Careem → Transportation, MEPCO → Bills) are chosen by us; one real shop was
placed in the wrong list (DOST Shop: Shopping instead of Food), which later appears as an error in the results.

## 2.3 Assistant questions (`ml/datasets/assistant/`)

| File | Questions | Use |
|---|---|---|
| `intents_train.jsonl` | 158 | Training (English + Roman Urdu, 10 intents) |
| `intents_test.jsonl` | 49 | Test – different phrasings, no overlap with training |
| `rough_questions.jsonl` | 102 | Stress test in an informal style (typos, mixed language); 68 for training, **34 held out** |
| `intents_real_user.jsonl` | 14 | Questions typed by a real user in the app – never trained on |

Intents: spending_total, income_total, category_breakdown, top_payees, recent_transactions, compare_months,
last_balance, extreme_transaction (largest / smallest), help, out_of_scope.
