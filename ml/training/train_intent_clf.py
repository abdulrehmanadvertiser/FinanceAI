"""
Intent classifier for the AI assistant: what is the user asking for?

Intents: spending_total, income_total, category_breakdown, top_payees,
recent_transactions, compare_months, last_balance, extreme_transaction
(largest / smallest), help, out_of_scope.

Questions are in English AND Roman Urdu ("is mahine kitna kharch hua").
Roman Urdu has no fixed spelling (kharch / kharcha / kharach), so we compare:
  A) word n-grams only
  B) word n-grams + character n-grams   (sub-word pieces survive spelling changes)
The test set uses different phrasings from the training set (no overlap).

Run from the project root:  python ml/training/train_intent_clf.py
Saves: ml/models/intent_clf.joblib  and  docs/results/intent_classifier.md
"""
import json
from datetime import date
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parents[2]


def load(name, split=None):
    rows = [json.loads(l) for l in open(ROOT / f"ml/datasets/assistant/{name}", encoding="utf-8")]
    if split:
        rows = [r for r in rows if r.get("split") == split]
    return [r["text"] for r in rows], [r["intent"] for r in rows]


def build(use_chars):
    word = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True)
    feats = FeatureUnion([("word", word),
                          ("char", TfidfVectorizer(lowercase=True, analyzer="char_wb", ngram_range=(2, 5),
                                                   sublinear_tf=True))]) if use_chars else word
    return Pipeline([("features", feats),
                     ("clf", LogisticRegression(max_iter=3000, C=10, class_weight="balanced"))])


def main():
    Xtr, ytr = load("intents_train.jsonl")
    rough = ROOT / "ml/datasets/assistant/rough_questions.jsonl"
    if rough.exists():                       # 2/3 of the rough questions; the other 1/3 stays held out
        Xr, yr = load("rough_questions.jsonl", split="train")
        Xtr, ytr = Xtr + Xr, ytr + yr
    Xte, yte = load("intents_test.jsonl")
    lines = [f"# Assistant intent classifier ({date.today()})", "",
             f"Train: {len(Xtr)} questions, test: {len(Xte)} different questions (English + Roman Urdu).", "",
             "| Features | Test accuracy | Macro-F1 |", "|---|---|---|"]
    models = {}
    for label, chars in [("word n-grams", False), ("word + char n-grams", True)]:
        m = build(chars).fit(Xtr, ytr)
        pred = m.predict(Xte)
        models[label] = (m, pred)
        lines.append(f"| {label} | {accuracy_score(yte, pred):.1%} | {f1_score(yte, pred, average='macro'):.1%} |")

    best, pred = models["word + char n-grams"]
    lines += ["", "## Per-intent results (word + char n-grams)", "```",
              classification_report(yte, pred, zero_division=0), "```", "", "## Mistakes", "```"]
    for x, y, p in zip(Xte, yte, pred):
        if y != p:
            lines.append(f"{x!r}: true={y} pred={p}")
    lines.append("```")

    # Real questions typed by the user in the app (never used for training).
    real_path = ROOT / "ml/datasets/assistant/intents_real_user.jsonl"
    if real_path.exists():
        Xr, yr = load("intents_real_user.jsonl")
        pr = best.predict(Xr)
        lines += ["", f"## Real questions typed by the user ({len(Xr)}, never trained on)",
                  f"Accuracy: {accuracy_score(yr, pr):.1%}", "```"]
        lines += [f"{'OK  ' if y == p else 'MISS'} {x!r}: true={y} pred={p}" for x, y, p in zip(Xr, yr, pr)]
        lines.append("```")
    if rough.exists():
        Xh, yh = load("rough_questions.jsonl", split="heldout")
        ph = best.predict(Xh)
        lines += ["", f"## Held-out rough questions ({len(Xh)}, never trained on)",
                  f"Accuracy: {accuracy_score(yh, ph):.1%}"]

    report = "\n".join(lines)
    print(report)
    joblib.dump(best, ROOT / "ml/models/intent_clf.joblib")
    (ROOT / "docs/results/intent_classifier.md").write_text(report + "\n", encoding="utf-8")
    print("\nSaved model -> ml/models/intent_clf.joblib")


if __name__ == "__main__":
    main()
