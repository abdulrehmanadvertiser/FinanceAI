# 5. Limitations and Future Work

## 5.1 Limitations

| Area | Limitation | Evidence |
|---|---|---|
| Data | Few real formats (4 sources, 50 messages); the Easypaisa test has only 7 messages, so one error moves the score by 14 points | §2.1, §4.1 |
| Extraction | Each new bank needs templates or rules; regex reached 83% on an unseen format, NER 76% ± 23 | §4.1 |
| Categories | No training examples for ATM withdrawals or debit-card purchases; merchant lists are hand-made | §4.2 |
| Assistant | Bag-of-n-grams intent model confuses intents that share words; 10 question types only (no "average payment") | §4.3 |
| Self-transfer | Needs the user to enter every spelling of their name | §3.3 |
| Scope | Single user, local SQLite, manual SMS paste (no automatic SMS reading) | §1 |
| Not built | Unusual-spending detection and receipt OCR from the proposal | – |

## 5.2 Future work

1. **More real data** – messages from more banks (HBL, UBL, Allied, SadaPay, NayaPay), each new bank first used as an
   unseen test, then added to training (the v1 → v2 → v3 process of this project).
2. **Learning from corrections** – categories fixed by the user are already stored as `category_source = user`; they can
   be used to retrain the classifier and to remember per-merchant choices.
3. **Unusual-spending detection** – robust z-score (median/MAD) per category and Isolation Forest, evaluated on history
   with injected anomalies, once a month or more of real data exists.
4. **Assistant** – a small multilingual transformer for intents, rules that require comparison/superlative words, more
   question types (average, per-merchant trends).
5. **Receipt OCR** – Tesseract for printed receipts, feeding the same extraction pipeline.
6. **Automatic input** – an Android companion app that forwards transaction SMS, and PostgreSQL for multi-user use.
