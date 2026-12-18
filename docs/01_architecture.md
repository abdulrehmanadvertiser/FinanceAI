# 1. System Architecture

FinanceAI is a local web application with three layers: a **React** front end, a **FastAPI** back end that contains
the whole NLP pipeline, and a **SQLite** database. Nothing is sent to an external service.

![Pipeline](figures/fig1_pipeline.png)

*Figure 1 – Data flow. (A) an SMS becomes a stored transaction; (B) a question becomes an answer computed from the stored transactions.*

## 1.1 Components

| Layer | Technology | Responsibility |
|---|---|---|
| Front end | React 19, Vite, Tailwind CSS 4, Recharts | Dashboard, SMS input, transaction list, assistant chat, settings |
| API | FastAPI, Pydantic | Validation, REST endpoints, automatic documentation (`/docs`) |
| NLP pipeline | Python, regex, spaCy 3.8, scikit-learn | Normalisation, extraction, classification, question understanding |
| Storage | SQLAlchemy + SQLite | Transactions, user, chat history; backups and integrity checks |
| Training | scripts in `ml/` | Data generation, model training, evaluation, figures |

## 1.2 Back-end modules (`backend/app/`)

| Module | Purpose |
|---|---|
| `nlp/preprocess.py` | Normalise whitespace, amounts (`PKR 1,000.00` → 1000.0), dates (4 formats → ISO), times, channels |
| `nlp/regex_extractor.py` | Fixed-shape fields: amount, date, time, TID, channel, fee, balance, direction |
| `nlp/tokenizer.py` | Custom spaCy tokenizer (splits `TID:4128…` so the ID can be an entity) |
| `nlp/categorizer.py` | Text cleaning for the classifier, self-transfer rule, model loading |
| `nlp/query_parser.py` | Period, category, payee and language detection in assistant questions |
| `services/pipeline.py` | **Hybrid** merge: regex first, NER for names and missing fields; records the source of every field |
| `services/reports.py` | Deterministic summaries: totals, categories, top payees, time series, month comparison |
| `services/assistant.py` | Intent classification → slot extraction → database query → templated answer |
| `services/backup.py` | Backups (SQLite backup API), integrity check, one-time move out of OneDrive |
| `routes/*` | REST endpoints (table below) |

## 1.3 REST API

| Method & path | Purpose |
|---|---|
| `PUT /api/me` | Owner's name(s) as banks spell them (for the self-transfer rule) |
| `POST /api/messages/parse` | Run the pipeline on one SMS without saving (preview) |
| `POST /api/transactions/from-sms` · `/from-sms/bulk` | Parse and save; duplicates are detected and skipped |
| `POST /api/transactions` | Manual (cash) entry |
| `GET /api/transactions` | List with date / category / text filters |
| `PATCH /api/transactions/{id}` · `DELETE …` | Correct a category (stored as `user`) · delete |
| `GET /api/reports/summary` · `/timeseries` · `/overview` | Totals, by category, top payees; daily/weekly/monthly; this vs last month |
| `POST /api/chats/ask` · `GET /api/chats` · `GET/PATCH/DELETE /api/chats/{id}` | Assistant with saved conversations |
| `GET /api/system/database` · `POST /api/system/backup` | Database location, health, backups |

## 1.4 Database

```mermaid
erDiagram
    USERS ||--o{ TRANSACTIONS : owns
    USERS ||--o{ CHAT_SESSIONS : owns
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains
    USERS { int id PK  string name }
    TRANSACTIONS {
        int id PK
        int user_id FK
        float amount
        string direction "debit / credit"
        date txn_date
        time txn_time
        string counterparty
        string channel
        float fee
        float balance
        string txn_ref "bank TID"
        string category
        float category_confidence
        string category_source "model / rule / user"
        string source "sms / manual"
        text raw_text
        string dedupe_key "unique per user"
    }
    CHAT_SESSIONS { int id PK  int user_id FK  string title  datetime updated_at }
    CHAT_MESSAGES { int id PK  int session_id FK  string role  text text  json meta }
```

**Reliability measures**

| Measure | Effect |
|---|---|
| Unique `(user_id, dedupe_key)` | The same SMS is never stored twice (TID + amount + date, or a hash of the text when there is no TID) |
| One transaction per question/answer | A chat never contains a question without its answer |
| `journal_mode=WAL`, `synchronous=FULL` | A crash or power cut cannot leave a half-written file; "saved" means on disk |
| `foreign_keys=ON` + cascade | Deleting a chat removes its messages; no orphan rows |
| Integrity check + backups at start-up | Last 14 consistent snapshots, made with SQLite's backup API |
| Live file outside OneDrive | A sync tool can never copy the file mid-write; backups (closed files) are synced instead |

The code uses SQLAlchemy, so moving to PostgreSQL is one environment variable (`FINANCEAI_DATABASE_URL`).

## 1.5 Testing

`backend/tests/test_api.py` – 15 automated tests on a temporary database: parsing, saving, duplicates, self-transfer,
reports arithmetic, assistant answers (English, Roman Urdu, spelling variants), chat history, cascade delete,
database settings and backups, and a regression test that the real database is never copied into a test.
