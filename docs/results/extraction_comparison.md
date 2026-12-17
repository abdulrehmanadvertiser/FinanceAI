# Extraction comparison (2026-12-17)

Field accuracy averaged over: amount, date, time, txn_id, channel. NER = mean ± std over seeds.

| Real test batch | n | Regex v2 | NER v1 (3 seeds) | NER v2 (3 seeds) |
|---|---|---|---|---|
| batch1: JazzCash + bank (formats used since v1) | 20 | 100.0% | 100.0% ± 0.0% | 100.0% ± 0.0% |
| batch2: Meezan + Telenor (unseen by v1, used by v2) | 23 | 100.0% | 72.5% ± 1.0% | 100.0% ± 0.0% |
| batch3: Easypaisa (unseen by ALL versions) | 7 | 82.9% | 73.3% ± 5.9% | 76.2% ± 22.9% |

Per-field detail (NER = mean over seeds):
```
batch1 - JazzCash + bank (formats used since v1)  (n=20)
  method         amount     date     time   txn_id  channel
  regex            100%     100%     100%     100%     100%
  NER v1           100%     100%     100%     100%     100%
  NER v2           100%     100%     100%     100%     100%

batch2 - Meezan + Telenor (unseen by v1, used by v2)  (n=23)
  method         amount     date     time   txn_id  channel
  regex            100%     100%     100%     100%     100%
  NER v1           100%      86%      22%      93%      62%
  NER v2           100%     100%     100%     100%     100%

batch3 - Easypaisa (unseen by ALL versions)  (n=7)
  method         amount     date     time   txn_id  channel
  regex            100%     100%     100%      14%     100%
  NER v1           100%      48%      62%      57%     100%
  NER v2           100%      62%      71%      48%     100%
```
