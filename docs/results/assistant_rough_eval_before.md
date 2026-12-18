# Assistant stress test on rough questions [before] (2026-12-17)

| Split | n | Intent acc. | Period acc. | Category acc. | Answered correctly | Refused (safe) | WRONG answer |
|---|---|---|---|---|---|---|---|
| train | 68 | 80.9% | 94.9% | 98.5% | 51 | 11 | 6 |
| heldout | 34 | 79.4% | 96.4% | 93.9% | 25 | 5 | 4 |
| all | 102 | 80.4% | 95.4% | 97.0% | 76 | 16 | 10 |

Note: the 'train' split may be used for training; judge improvements on 'heldout' only.

## Problems
```
[train  ] 'is month kitny pese lag gaye': intent compare_months (36%) should be spending_total -> WRONG; period None should be this month
[heldout] 'khany peeny pe kitna lga pichly hafty': period None should be last week; category None should be Food
[train  ] 'my food expence this month': intent compare_months (34%) should be spending_total -> refused
[heldout] 'transport ka kharcha pichle mahine': intent compare_months (39%) should be spending_total -> WRONG
[train  ] 'how much cash i withdrew': intent income_total (47%) should be spending_total -> WRONG; category None should be Cash Withdrawal
[train  ] 'total credit this week': intent spending_total (46%) should be income_total -> WRONG
[train  ] 'paisy kitny aye kal': intent spending_total (27%) should be income_total -> refused
[heldout] 'money in this month': intent compare_months (33%) should be income_total -> refused
[heldout] 'spending categories last month': intent compare_months (47%) should be category_breakdown -> WRONG
[train  ] 'kahan kahan kharch kia pichly hafty': period None should be last week
[heldout] 'kin kin cheezon pe paise lagaye 10 din mein': intent income_total (22%) should be category_breakdown -> refused
[heldout] 'sab se zyada pese kisko bheje': category Transfer should be None
[train  ] 'kisko kitna diya is mahiny': intent spending_total (58%) should be top_payees -> WRONG
[train  ] 'kal kya kya kharch kiya dikhao': intent spending_total (34%) should be recent_transactions -> refused
[train  ] 'kharcha barh gaya hai kya': intent spending_total (27%) should be compare_months -> refused
[heldout] 'did my expenses go down': intent category_breakdown (54%) should be compare_months -> WRONG
[train  ] 'baqaya raqam kitni hai': intent income_total (33%) should be last_balance -> refused
[train  ] 'bal check': intent out_of_scope (22%) should be last_balance -> refused
[train  ] 'lowest payment pichly hafty': period None should be last week
[train  ] 'max kharcha ek dafa mein kitna kia': intent spending_total (48%) should be extreme_transaction -> WRONG
[heldout] 'smallest spend in november': intent spending_total (42%) should be extreme_transaction -> WRONG
[heldout] 'how does this work': intent compare_months (30%) should be help -> refused
[train  ] 'aoa': intent out_of_scope (30%) should be help -> refused
[train  ] 'shadi pe kitna kharch krna chahiye': intent spending_total (76%) should be out_of_scope -> WRONG
```
