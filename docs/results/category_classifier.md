# Category classifier results (2026-12-17)

Model: TF-IDF (word 1-2 grams, numbers masked) + Logistic Regression, trained on 3193 v2 synthetic messages.

## Synthetic test (807 messages)
Text category : accuracy 100.0%, macro-F1 100.0%
After self-transfer rule: accuracy 98.4%

## Real hand-labeled messages
| Batch | n | Text category acc. | Final category acc. (with rule) |
|---|---|---|---|
| batch1 | 20 | 90.0% | 90.0% |
| batch2 | 23 | 100.0% | 100.0% |
| batch3 | 7 | 14.3% | 14.3% |
| **all** | 50 | 84.0% | 84.0% (macro-F1 48.4%) |

### Confusion matrix, real messages, final category
```
  rows = true category, columns = predicted
                      Bills   Cash W    Food  Income  Self T  Shoppi  Transf  Transp
  Bills and Utilities       1       0       0       0       0       0       0       0
  Cash Withdrawal          0       0       0       0       0       0       5       0
  Food                     0       0       0       0       0       2       0       0
  Income                   0       0       0      10       0       0       0       0
  Self Transfer            0       0       0       0      11       0       0       0
  Shopping                 0       0       0       0       0       0       0       0
  Transfer                 0       0       0       0       0       0      20       0
  Transportation           0       0       0       0       0       0       1       0
```

### Every mistake on real messages
```
[batch1:17] true='Food' pred='Shopping'
    Rs 100.00 paid to DOST Shop, Till ID: 984774007 on 08/12/2026 at 19:36:50. Fee 0.00, TID: 412870150287 via QR Code.
[batch1:18] true='Food' pred='Shopping'
    Rs 90.00 paid to DOST Shop, Till ID: 984774007 on 08/12/2026 at 19:34:50. Fee 0.00, TID: 412870154631 via QR Code.
[batch3:2] true='Cash Withdrawal' pred='Transfer'
    Trx ID 61209384716. You have successfully withdrawn Rs. 5,000.00 on 21-11-2026 15:56. Fee for this transaction is Rs. 0.
[batch3:3] true='Cash Withdrawal' pred='Transfer'
    Trx ID 61207159382. You have successfully withdrawn Rs. 20,000.00 on 21-11-2026 14:50. Fee for this transaction is Rs. 0
[batch3:4] true='Cash Withdrawal' pred='Transfer'
    Trx ID 60873926105. You have successfully withdrawn Rs. 500.00 on 14-11-2026 13:58. Fee for this transaction is Rs. 0.00
[batch3:5] true='Transportation' pred='Transfer'
    Txn ID 59928364017. Debit Card No. ***6623. You have paid Rs. 350.00 at SHELL BAHAWALPUR S/S     MULTAN       PK on 2026
[batch3:6] true='Cash Withdrawal' pred='Transfer'
    Trx ID 58730416928. You have successfully withdrawn Rs. 13,000.00 on 28-09-2026 08:26. Fee for this transaction is Rs. 0
[batch3:7] true='Cash Withdrawal' pred='Transfer'
    Trx ID 58694127350. You have successfully withdrawn Rs. 20,000.00 on 27-09-2026 09:57. Fee for this transaction is Rs. 0
```

### Strongest words per category (what the model learned)
```
Bills and Utilities  against consumer, against, consumer id, consumer, xxxxxxx, mobile load
Education            coursera, coursera till, to coursera, beaconhouse, to beaconhouse, beaconhouse till
Entertainment        joyland till, to joyland, joyland, spotify, to spotify, spotify till
Food                 to kababjees, kababjees till, kababjees, to mcdonald, mcdonald, mcdonald till
Healthcare           lab, lab till, pharmacy till, pharmacy, watson till, watson
Income               received, received from, rs received, pkr received, from, to your
Self Transfer        rs balance, paid via, balance rs, jazzcash on, balance, tid iban
Shopping             daraz, daraz till, to daraz, to al, al, bata
Transfer             sent, sent to, rs sent, pkr sent, raast, from your
Transportation       pso, pso till, to pso, to careem, careem, careem till
```

Training label counts: Transfer 1330, Income 666, Bills and Utilities 417, Self Transfer 160, Entertainment 121, Education 114, Transportation 102, Shopping 100, Healthcare 99, Food 84
