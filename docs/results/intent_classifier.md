# Assistant intent classifier (2026-12-17)

Train: 226 questions, test: 49 different questions (English + Roman Urdu).

| Features | Test accuracy | Macro-F1 |
|---|---|---|
| word n-grams | 79.6% | 78.9% |
| word + char n-grams | 91.8% | 91.8% |

## Per-intent results (word + char n-grams)
```
                     precision    recall  f1-score   support

 category_breakdown       1.00      1.00      1.00         5
     compare_months       1.00      1.00      1.00         4
extreme_transaction       0.83      1.00      0.91         5
               help       1.00      0.75      0.86         4
       income_total       1.00      1.00      1.00         5
       last_balance       1.00      1.00      1.00         4
       out_of_scope       0.75      0.75      0.75         4
recent_transactions       1.00      0.80      0.89         5
     spending_total       0.80      1.00      0.89         8
         top_payees       1.00      0.80      0.89         5

           accuracy                           0.92        49
          macro avg       0.94      0.91      0.92        49
       weighted avg       0.93      0.92      0.92        49

```

## Mistakes
```
'my biggest recipients': true=top_payees pred=extreme_transaction
'list my recent spending': true=recent_transactions pred=spending_total
'what should i ask': true=help pred=out_of_scope
'translate this to french': true=out_of_scope pred=spending_total
```

## Real questions typed by the user (14, never trained on)
Accuracy: 100.0%
```
OK   'hi': true=help pred=help
OK   'WHERE I MADE THE LARGGEST TRANSACTION?': true=extreme_transaction pred=extreme_transaction
OK   'WHICH IS MY MOST SMALL TRANSACTION?': true=extreme_transaction pred=extreme_transaction
OK   'KLL KI DATE MN KITNA KHARCH HOA?': true=spending_total pred=spending_total
OK   'AJ KITNA KHARACH HOAA?': true=spending_total pred=spending_total
OK   'hey': true=help pred=help
OK   'What is my balance?': true=last_balance pred=last_balance
OK   'khane pr last 7 days mn kitna khrach hoa?': true=spending_total pred=spending_total
OK   'mujhy 7 days ki tafseel btao': true=category_breakdown pred=category_breakdown
OK   'lasst 7 days mn kin kin category mn khrach hoa our kin mn khrach nai hoa?': true=category_breakdown pred=category_breakdown
OK   'what is the largest transaction i made in last 7 days?': true=extreme_transaction pred=extreme_transaction
OK   'what is the smallest transaction i made in last 7 days?': true=extreme_transaction pred=extreme_transaction
OK   'where i paid my most of the money in this month/': true=top_payees pred=top_payees
OK   'what is the expense that i should not make/': true=out_of_scope pred=out_of_scope
```

## Held-out rough questions (34, never trained on)
Accuracy: 73.5%
