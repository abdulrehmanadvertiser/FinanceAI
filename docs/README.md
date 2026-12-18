# Documentation

Material for the project report. Each file corresponds to one report chapter; figures are in [`figures/`](figures/),
raw result tables in [`results/`](results/).

| File | Report chapter |
|---|---|
| [01_architecture.md](01_architecture.md) | System design, API, database, reliability |
| [02_dataset.md](02_dataset.md) | Real and synthetic data, anonymisation, labels |
| [03_methodology.md](03_methodology.md) | NLP / ML methods and evaluation protocol |
| [04_results.md](04_results.md) | Results with tables, figures and discussion |
| [05_limitations_future_work.md](05_limitations_future_work.md) | Limitations and future work |

## Suggested report structure

1. **Introduction** – problem, objectives (proposal §1–3)
2. **Related work / background** – expense trackers, NER, text classification, rule-based vs statistical IE
3. **System design** – `01_architecture.md`
4. **Data** – `02_dataset.md`
5. **Methodology** – `03_methodology.md`
6. **Implementation** – tech stack, screenshots of every page
7. **Results and evaluation** – `04_results.md`
8. **Limitations and future work** – `05_limitations_future_work.md`
9. **Conclusion**
10. **Appendix** – how to run (main README), test list, example SMS formats

## Figures

| File | Shows |
|---|---|
| fig1_pipeline.png | Data flow: SMS → transaction, question → answer |
| fig2_extraction_comparison.png | Regex vs NER v1 vs NER v2 on three real test sets |
| fig3_extraction_unseen_per_field.png | Per-field accuracy on the unseen Easypaisa format |
| fig4_category_confusion.png | Category classifier confusion matrix, 50 real SMS |
| fig5_intent_features.png | Word vs word + character n-grams for Roman Urdu intents |
| fig6_assistant_rough_test.png | 102-question stress test, held-out before/after |
| fig7_datasets.png | Synthetic data by category; real test batches |

Regenerate: `pip install matplotlib` then `python ml\training\make_figures.py`.

## Screenshots

In `docs/screenshots/` (names of private people are blurred):

| File | Shows |
|---|---|
| dashboard.jpg | Monthly totals, month-on-month change |
| dashboard_charts.jpg | Spending by category |
| add_sms_preview.jpg | What the NLP pipeline extracted, and which method found each field |
| transactions.jpg | Transaction list with editable categories |
| assistant_chat.jpg | Assistant answering English and Roman Urdu questions |
| api_docs.jpg | FastAPI interactive docs |
