# Assistant intent classifier (2026-12-17)

Train: 142 questions, test: 44 different questions (English + Roman Urdu).

| Features | Test accuracy | Macro-F1 |
|---|---|---|
| word n-grams | 79.5% | 79.4% |
| word + char n-grams | 88.6% | 89.0% |

## Per-intent results (word + char n-grams)
```
                     precision    recall  f1-score   support

 category_breakdown       1.00      1.00      1.00         5
     compare_months       0.80      1.00      0.89         4
               help       1.00      0.75      0.86         4
       income_total       1.00      0.80      0.89         5
       last_balance       1.00      1.00      1.00         4
       out_of_scope       0.75      0.75      0.75         4
recent_transactions       0.80      0.80      0.80         5
     spending_total       0.78      0.88      0.82         8
         top_payees       1.00      1.00      1.00         5

           accuracy                           0.89        44
          macro avg       0.90      0.89      0.89        44
       weighted avg       0.90      0.89      0.89        44

```

## Mistakes
```
'expenses for groceries this month': true=spending_total pred=compare_months
'total credits last month': true=income_total pred=spending_total
'list my recent spending': true=recent_transactions pred=spending_total
'what should i ask': true=help pred=out_of_scope
'translate this to french': true=out_of_scope pred=recent_transactions
```
