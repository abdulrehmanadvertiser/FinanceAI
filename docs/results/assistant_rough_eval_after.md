# Assistant stress test on rough questions [after] (2026-12-17)

| Split | n | Intent acc. | Period acc. | Category acc. | Answered correctly | Refused (safe) | WRONG answer |
|---|---|---|---|---|---|---|---|
| train | 68 | 100.0% | 100.0% | 100.0% | 68 | 0 | 0 |
| heldout | 34 | 73.5% | 100.0% | 100.0% | 23 | 6 | 5 |
| all | 102 | 91.2% | 100.0% | 100.0% | 91 | 6 | 5 |

Note: the 'train' split may be used for training; judge improvements on 'heldout' only.

## Problems
```
[heldout] 'kal kitny pese udaye': intent income_total (60%) should be spending_total -> WRONG
[heldout] 'transport ka kharcha pichle mahine': intent compare_months (46%) should be spending_total -> WRONG
[heldout] 'money in this month': intent compare_months (33%) should be income_total -> refused
[heldout] 'spending categories last month': intent compare_months (51%) should be category_breakdown -> WRONG
[heldout] 'kin kin cheezon pe paise lagaye 10 din mein': intent spending_total (23%) should be category_breakdown -> refused
[heldout] 'konsi dukan pe sab se ziada kharch kia': intent extreme_transaction (32%) should be top_payees -> refused
[heldout] 'did my expenses go down': intent category_breakdown (52%) should be compare_months -> WRONG
[heldout] 'smallest spend in november': intent spending_total (42%) should be extreme_transaction -> WRONG
[heldout] 'how does this work': intent compare_months (29%) should be help -> refused
```
