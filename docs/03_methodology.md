# 3. Methodology

The project followed one rule throughout: **every model is judged on real messages it has never seen**, and a test
set is never used to design the thing it tests.

## 3.1 Text pre-processing

Real messages write the same information in many ways, e.g. amounts `PKR 1,000.00` / `Rs. 100` / `Rs 93.0` and dates
`22-Nov-2026` / `2026-12-16` / `10/12/2026` / `17-12-2026`. `preprocess.py` collapses whitespace and converts every
variant to one form (number, ISO date, 24-hour time, canonical channel name). Dates are always read **day first**, as in
Pakistan.

## 3.2 Information extraction

**Rule-based (regex).** One pattern per fixed-shape field. The fee and balance are found first so that the main amount
is never taken from them. The channel is the last `via X` (or `as X payment` for Meezan); direction comes from verbs
such as *sent, paid, purchased* vs *received, credited*.

**Named Entity Recognition (spaCy).** A blank English pipeline (`tok2vec` + `ner`) trained from scratch on the synthetic
messages, 80/10/10 train/dev/test split stratified by template. spaCy's default tokenizer kept `TID:412870563921` as
one token, which made 1,432 of 3,000 TID labels impossible to learn; a custom tokenizer rule (split a colon between a
letter and a digit) fixed every misalignment. Training uses early stopping (patience 600 steps, max 2,000) and, because
neural training depends on the random start, **three seeds** per data version; results are reported as mean ± standard
deviation.

**Hybrid merge.** Chosen from the comparison in Chapter 4: regex for fixed-shape fields; NER fills a field the regex
could not find and is the only source of person/merchant names. Each stored field records `regex` or `ner`.

## 3.3 Transaction categorisation

**Model:** TF-IDF on word uni- and bi-grams → Logistic Regression (balanced class weights). Before vectorisation the
greeting (which contains the user's own name) is removed, text is lower-cased and **every number becomes `#`**, so the
model cannot memorise amounts or IDs. Logistic Regression was chosen as a transparent baseline: its strongest words per
category can be printed and explained (e.g. Transfer ← *sent, sent to, raast*; Healthcare ← *lab, pharmacy, watson*).

**Self-transfer rule.** "Sent to AHMED RAZA" looks the same whether or not the user is Ahmed Raza, so this cannot be
learned from text. The user enters every spelling of their name (e.g. `ABDUR REHMAN, ABDUL REHMAN`); if one of them
appears as a whole phrase (not inside the greeting), Transfer/Income becomes **Self Transfer** and is excluded from
spending and income. Single-word names are ignored because "ABDUL" would also match "ABDUL HAMEED".

## 3.4 Reports

All figures are computed by plain arithmetic over stored rows (`services/reports.py`), never by a language model:
expense = debits excluding self-transfers; income = credits excluding self-transfers; grouping by day, ISO week or month.

## 3.5 Natural-language assistant

1. **Intent classification (ML).** TF-IDF on word 1–2-grams **plus character 2–5-grams** → Logistic Regression over
   10 intents. Character n-grams were added because Roman Urdu has no fixed spelling (*kharch / kharcha / kharach*).
2. **Slot extraction (rules).** Period (*aaj, kal, pichle hafte, is mahine, last 7 days, November…*), category
   (*khana, petrol, bijli…*) and payee (only names that exist in the user's own data). Spelling is normalised by
   collapsing repeated letters (*aaj → aj, kll → kl, hoaa → hoa*). Replies are in Roman Urdu when the question is.
3. **Grounded answer.** A database query fills a fixed template; the response also returns the numbers and transaction
   IDs used, which the UI shows under every answer.
4. **Confidence policy.** < 35%: refuse and ask to rephrase; 35–55%: answer but state what was understood; when no
   period is given, say that the current month was used.

## 3.6 Evaluation protocol

| Practice | Why |
|---|---|
| Real test sets, never used for training | Synthetic test scores were 100% everywhere and meaningless on their own |
| A batch from a new bank is held out before each improvement (v1 → Meezan, v2 → Easypaisa) | Measures generalisation to formats the system has not seen |
| Same metric for regex and NER (field accuracy after normalisation) | An earlier comparison mixed message-level and entity-level scores; corrected |
| 3 seeds for neural models, mean ± std | One run of the same model gave 66% and another 30% on the same 7 messages |
| Train / held-out split of new questions (68 / 34) | Adding questions to training cannot inflate the reported score |
| Questions from a real user kept separate | Closest measure of real use |
| Regression tests for every bug found | A fixed bug cannot silently return |
