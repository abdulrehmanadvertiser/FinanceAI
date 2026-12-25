# FinanceAI — AI-Powered Personal Finance & Expense Intelligence System

Turn the transaction SMS you already receive from your bank or mobile wallet into an organised, searchable
expense record, with **no manual entry**. FinanceAI reads Pakistani bank and wallet messages (JazzCash, Meezan Bank,
Easypaisa, Raast, 1Link, IBFT), extracts every detail with **Natural Language Processing**, categorises each transaction
with **Machine Learning**, and lets you ask questions about your money in **English or Roman Urdu**.

> Course project – **Natural Language Processing**, Department of Artificial Intelligence,
> **The Islamia University of Bahawalpur**.
> Team: **Abdul Rehman** · **Muhammad Muzammil**

```
"Rs 850.00 paid to KFC, Till ID: 912345678 on 15/12/2026 at 20:14:05. Fee 0.00, TID: 412870700001 via QR Code."
        │
        ▼
 amount 850 · date 2026-12-15 · time 20:14 · merchant KFC · channel QR · TID 412870700001 · category Food (75%)
        │
        ▼
 "is mahine khane par kitna kharch hua?"  →  "Is mahine aap ne Food par Rs 1,040 kharch kiye (3 transactions)."
```

---

## Features

| | |
|---|---|
| **SMS → transaction** | Paste one or hundreds of messages (WhatsApp prefixes are removed automatically). Amount, date, time, transaction ID, channel, fee, balance and the other party are extracted. |
| **Hybrid extraction** | Regular expressions for fixed-shape fields, a custom-trained **spaCy NER** model for names and as a fall-back. Every field records which method found it. |
| **Categorisation** | TF-IDF + Logistic Regression into 12 categories (Food, Transportation, Bills, …) plus a rule that recognises **transfers between your own accounts** so they are never counted as spending. |
| **Duplicate protection** | The same SMS pasted twice is stored once (bank TID + amount + date, or a fingerprint of the text). |
| **Dashboard** | Monthly spending, income and net; month-on-month change; daily chart; spending by category; top payees. |
| **Transactions** | Search, filter, fix a wrong category (your correction is remembered as `user`), delete, add cash entries by hand. |
| **AI assistant** | Bilingual (English / Roman Urdu) questions → ML intent classifier + rule-based parser → answers **computed from the database**, never invented. Low-confidence questions are refused or flagged. |
| **Chat history** | ChatGPT-style saved conversations: new chat by default, previous chats in a sidebar. |
| **Safe storage** | SQLite with WAL + full sync, foreign keys, all-or-nothing saves, integrity check and automatic rotating backups. |

## Screenshots

| Dashboard | Assistant (English + Roman Urdu) |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.jpg) | ![Assistant](docs/screenshots/assistant_chat.jpg) |
| **SMS preview: how each field was found** | **Transactions** |
| ![Add SMS](docs/screenshots/add_sms_preview.jpg) | ![Transactions](docs/screenshots/transactions.jpg) |

Names of private people are blurred.

## How it works

```mermaid
flowchart LR
    A[Bank / wallet SMS] --> B[Preprocessing<br/>normalise spaces, amounts, dates]
    B --> C[Regex extractor<br/>amount, date, time, TID, channel, fee, balance]
    B --> D[spaCy NER<br/>person, merchant + fall-back fields]
    C --> E[Hybrid merge]
    D --> E
    E --> F[Category classifier<br/>TF-IDF + Logistic Regression]
    F --> G[Self-transfer rule]
    G --> H[(SQLite database)]
    H --> I[Reports API]
    I --> J[React dashboard]
    K[Question EN / Roman Urdu] --> L[Intent classifier<br/>word + char n-grams]
    L --> M[Query parser<br/>period, category, payee]
    M --> N[Answer computed<br/>from the database]
    H --> N
```

More diagrams and the full design are in [`docs/`](docs/).

## Results (summary)

All numbers come from scripts in `ml/training/` and are saved in [`docs/results/`](docs/results/).
"Real" means genuine SMS from our own phones, anonymised and labelled by hand, **never used for training**.

**Field extraction** – average accuracy over amount, date, time, TID, channel ([details](docs/results/extraction_comparison.md))

| Real test set | n | Regex | NER (mean ± std, 3 seeds) |
|---|---|---|---|
| JazzCash + bank (formats seen in training) | 20 | 100% | 100% ± 0 |
| Meezan + Telenor (added in data v2) | 23 | 100% | 100% ± 0 |
| **Easypaisa (never seen)** | 7 | **82.9%** | 76.2% ± 22.9 |

Regex is more accurate and far more stable on unseen formats; NER is the only way to get names and recovers some fields
the regex misses — hence the hybrid design.

**Category classifier** – 84% on 50 real messages (100% on synthetic test). All 8 errors are explained by the
training data: 5 ATM withdrawals (a category absent from training), 1 unseen card format, 2 mislabelled in our generator.
([details](docs/results/category_classifier.md))

**Assistant intent classifier** – character n-grams handle Roman Urdu spelling variation
(*kharch / kharcha / kharach*): **79.6% → 91.8%** test accuracy; 14/14 questions typed by a real user classified
correctly. A 102-question "rough" stress test is reported honestly in
[`docs/results/`](docs/results/assistant_rough_eval_after.md).

## Run it on Windows

**Requirements:** Python **3.12**, Node.js **22** (20.19+ also works), Git.

```powershell
git clone https://github.com/abdulrehmanadvertiser/FinanceAI.git
cd FinanceAI

# 1. Python environment
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

# 2. Train the models (not stored in Git; ~2-5 minutes)
python ml\train_all.py

# 3. Check everything works
python -m pytest backend\tests -q

# 4. Start the backend  (terminal 1)
uvicorn app.main:app --reload --app-dir backend
```

```powershell
# 5. Start the frontend  (terminal 2)
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. API documentation: **http://127.0.0.1:8000/docs**.

First steps in the app: **Settings** → write your name as banks spell it (e.g. `ABDUR REHMAN, ABDUL REHMAN`) →
**Add SMS** → paste messages → **Dashboard** / **Assistant**.

Where the data lives: `%LOCALAPPDATA%\FinanceAI\financeai.db` (outside OneDrive, so syncing can never corrupt it).
Backups: `data\backups\` in the project (last 14 are kept). Both are excluded from Git.

On Linux/macOS use `python3 -m venv .venv`, `source .venv/bin/activate` and forward slashes; the database is then kept in `data/`.

## Put it online (use it on your phone)

The app installs on a phone from the browser (PWA). `render.yaml` and `Dockerfile` run everything as one free
[Render](https://render.com) service, with the data in a free [Neon](https://neon.com) PostgreSQL database.

1. **Neon:** create a project (region: Singapore) and copy its connection string (`postgresql://...`).
2. **Copy your data** (once, on the laptop): `pip install -r backend\requirements.txt`, then `python backend\copy_to_online.py`.
   The laptop database is only read. From then on use the online app on the laptop too: the two databases are not synced.
3. **Render:** New → Blueprint → this repository. Enter these variables (never put them in a file):
   - `FINANCEAI_DATABASE_URL`: the Neon connection string.
   - `FINANCEAI_OWNER_EMAIL`: your own email. The transactions saved so far belong to this email.
   - `FINANCEAI_SMTP_HOST`, `FINANCEAI_SMTP_USER`, `FINANCEAI_SMTP_PASSWORD`, `FINANCEAI_SMTP_FROM`: a mail account
     that sends the 6-digit login codes. For Gmail: host `smtp.gmail.com`, port 587 (`FINANCEAI_SMTP_PORT`), and an
     [app password](https://myaccount.google.com/apppasswords), not your normal password.
   - `FINANCEAI_SECRET` is generated by Render.
   If Render asks for a card, [Railway](https://railway.com) runs the same `Dockerfile`: New Project → GitHub repository,
   add the same variables and a long random `FINANCEAI_SECRET`, then Settings → Networking → Generate Domain.
4. **Phone:** open the address, type your email, enter the code from the email, then Chrome menu → *Add to Home screen*
   (iPhone: Safari → Share → *Add to Home Screen*).

Online, every person logs in with their own email and a 6-digit code (valid 10 minutes). Each person sees only their own
transactions; a new person starts with an empty app. On the laptop, where `FINANCEAI_ONLINE` is not set, there is no login.
The free server sleeps after 15 minutes without use; the next opening takes about a minute.

## Project structure

```
FinanceAI/
├── backend/
│   ├── app/
│   │   ├── nlp/          preprocess, regex extractor, custom tokenizer, categorizer, query parser
│   │   ├── services/     NLP pipeline, reports, assistant, backups
│   │   ├── routes/       REST API (transactions, messages, reports, assistant, chats, system)
│   │   ├── models/       database tables (SQLAlchemy)
│   │   └── main.py
│   └── tests/            15 automated API tests
├── frontend/             React + Vite + Tailwind + Recharts
├── ml/
│   ├── datagen/          synthetic SMS generator (templates copied from real formats)
│   ├── datasets/         real (anonymised) + synthetic data, assistant questions
│   ├── training/         training & evaluation scripts
│   └── train_all.py      rebuild every model
└── docs/                 design notes, diagrams, results
```

## Reproduce the evaluation

```powershell
python ml\train_all.py --full                    # all NER versions and seeds
python ml\training\compare_extractors.py         # regex vs NER table
python ml\training\train_category_clf.py         # category classifier report
python ml\training\train_intent_clf.py           # intent classifier report
python ml\training\eval_assistant_rough.py       # 102-question stress test
```

## Data and privacy

* Real messages in `ml/datasets/real/` are **anonymised**: names, phone numbers, account numbers, IBANs and transaction IDs
  were replaced with invented values; amounts, dates and message structure are unchanged.
* By default the app runs **only on your computer**. If you put it online, your transactions are stored in **your own**
  Neon database behind your password. The app never asks for a bank login.
* Your database and backups are excluded from Git (`.gitignore`). Only the three trained models the online server needs are included.

## Limitations

* Trained on a small set of real formats: JazzCash, Meezan Bank, one other bank, Easypaisa. New banks need new templates
  or labelled examples; regex accuracy on an unseen format was 83%.
* ATM withdrawals and debit-card purchases are not yet in the classifier's training data.
* The assistant understands 10 question types; it cannot yet answer e.g. "average payment".
* Unusual-spending detection (in the proposal) is postponed until enough real history is collected.
* Single user, local SQLite. The code is ready for PostgreSQL (one setting) but it was not needed for a personal app.

## Tech stack

Python 3.12 · FastAPI · SQLAlchemy · SQLite · spaCy 3.8 · scikit-learn · pytest ·
React 19 · Vite · Tailwind CSS 4 · Recharts

## Team

| | |
|---|---|
| **Abdul Rehman** | BS Artificial Intelligence, The Islamia University of Bahawalpur |
| **Muhammad Muzammil** | BS Artificial Intelligence, The Islamia University of Bahawalpur |
