# 4. Results

Exact outputs: [`docs/results/`](results/). Every table can be regenerated with the commands in the main README.

## 4.1 Extraction: regex vs NER

![Extraction](figures/fig2_extraction_comparison.png)

*Figure 3 – Field accuracy (amount, date, time, TID, channel) on real messages. NER bars show mean ± std over three seeds.*

| Real test set | n | Regex (v2 rules) | NER v1 | NER v2 |
|---|---|---|---|---|
| Batch 1 – JazzCash + bank (seen formats) | 20 | 100% | 100% ± 0.0 | 100% ± 0.0 |
| Batch 2 – Meezan + Telenor (unseen by v1) | 23 | 100% | 72.5% ± 1.0 | 100% ± 0.0 |
| Batch 3 – Easypaisa (unseen by all) | 7 | **82.9%** | 73.3% ± 5.9 | 76.2% ± **22.9** |

![Per field](figures/fig3_extraction_unseen_per_field.png)

*Figure 4 – Easypaisa, per field. Regex fails only on `Trx ID 6120…` (no colon, 14%); NER finds it more often (48–57%).*

**Findings**

1. On formats used for training, both methods are perfect — and therefore uninformative.
2. Adding Meezan templates (v2) fixed NER on Meezan (72.5% → 100%) but barely changed Easypaisa (73.3% → 76.2%,
   inside the seed variation). A model learns the formats it is shown, not formats in general.
3. NER is **unstable** on unseen formats: ±22.9 points between seeds of the same model. Regex gives the same answer every time.
4. Three general rules learned from batch 2 (`as RAAST payment`, `dd-mm-yyyy`, *purchased*) raised regex on the
   unseen Easypaisa batch; before them, the original regex got 52% of Meezan messages and 0% of Easypaisa messages fully right.
5. The methods fail on different fields, which motivated the **hybrid** design (§3.2).

## 4.2 Category classification

![Confusion](figures/fig4_category_confusion.png)

*Figure 5 – Confusion matrix on 50 real messages (final category, after the self-transfer rule).*

| Test | n | Accuracy |
|---|---|---|
| Synthetic test | 807 | 100% (98.4% after the self-transfer rule) |
| Real batch 1 | 20 | 90% |
| Real batch 2 | 23 | 100% |
| Real batch 3 | 7 | 14% |
| **All real** | **50** | **84%** (macro-F1 48.4%) |

All 8 errors trace back to the training data, not the model: 5 ATM withdrawals (*Cash Withdrawal* has no training
examples), 1 debit-card payment at a fuel station (format never seen), 2 payments to a shop that our generator had put in
the wrong category list. The low macro-F1 is caused by the categories with no correct prediction. Every self-transfer
(11/11) was recognised.

## 4.3 Assistant

![Intents](figures/fig5_intent_features.png)

*Figure 6 – Intent accuracy on 49 test questions written differently from the training questions.*

| Features | Test accuracy | Macro-F1 |
|---|---|---|
| Word n-grams | 79.6% | 78.9% |
| **Word + character n-grams** | **91.8%** | **91.8%** |

Questions typed by a real user in the app: **14/14** intents correct.

**Stress test with 102 informal questions** (typos, Roman Urdu/English mixing), 34 held out:

![Rough](figures/fig6_assistant_rough_test.png)

*Figure 7 – Held-out questions before and after adding the other 68 to training and fixing spelling rules.*

| Held-out (34) | Before | After |
|---|---|---|
| Intent | 79.4% | 73.5% |
| Period | 96.4% | **100%** |
| Category | 93.9% | **100%** |
| Wrong answers shown to the user | 4 | 5 |

The rule fixes (*pichly, hafty, mahiny, lasst*) were derived from the training questions only and generalised to the
held-out ones (100%). More training questions did **not** improve the intent classifier on new phrasings: a
bag-of-n-grams model cannot separate intents that share the same words (*kharcha … pichle mahine* can be a total, a
breakdown or a comparison). This is the main limitation of the assistant.

## 4.4 Behaviour in use

| Check | Result |
|---|---|
| 7 mixed test messages incl. a WhatsApp-prefixed one, an OTP and a duplicate | 5 saved, 1 duplicate skipped, OTP rejected |
| Dashboard totals vs manual calculation | Identical (e.g. December: spent Rs 9,130, self-transfers Rs 1,131 excluded) |
| Moving the database out of OneDrive | 25/25 transactions, user and chats preserved; old file untouched |
| Automated tests | 15/15 pass |
