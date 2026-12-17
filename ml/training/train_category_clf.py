"""
Train and evaluate the transaction CATEGORY classifier.

Model : TF-IDF (word 1-2 grams) + Logistic Regression  (scikit-learn)
Train : v2 synthetic messages (80%, stratified by template)
Test  : (a) the other 20% synthetic  (b) the 50 REAL hand-labeled messages

Label used for training ("text category"):
  the generator's category, EXCEPT Self Transfer that can only be known from
  the user's name -> mapped to Transfer / Income. The R7 format ("paid via
  JazzCash, A/C: <own number>") IS recognizable from text, so it stays
  "Self Transfer". The self-transfer RULE (categorizer.py) is applied after.

Run from the project root:   python ml/training/train_category_clf.py
Saves: ml/models/category_clf.joblib  and  docs/results/category_classifier.md
"""
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.nlp.categorizer import clean_for_classifier, final_category  # noqa: E402

out_lines = []

def say(s=""):
    print(s)
    out_lines.append(s)


def text_label(s):
    if s["category"] == "Self Transfer" and s["template_id"] != "R7_jc_own_account":
        return "Income" if "received" in s["template_id"] else "Transfer"
    return s["category"]


def split(samples, seed=42):
    by_t = defaultdict(list)
    for s in samples:
        by_t[s["template_id"]].append(s)
    rng = random.Random(seed)
    train, test = [], []
    for recs in by_t.values():
        rng.shuffle(recs)
        cut = int(len(recs) * 0.8)
        train += recs[:cut]
        test += recs[cut:]
    return train, test


def load_real():
    rows = []
    texts = {}
    for g in (json.loads(l) for l in open(ROOT / "ml/datasets/real/real_categories_gold.jsonl", encoding="utf-8")):
        b = g["batch"]
        if b not in texts:
            texts[b] = (ROOT / f"ml/datasets/real/real_sms_{b}_anonymized.txt").read_text(encoding="utf-8").splitlines()
        rows.append({**g, "text": texts[b][g["line"] - 1]})
    return rows


def confusion_table(y_true, y_pred):
    labels = sorted(set(y_true) | set(y_pred))
    short = {l: l[:6] for l in labels}
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    say("  rows = true category, columns = predicted")
    say("  " + " " * 18 + "".join(f"{short[l]:>8}" for l in labels))
    for l, row in zip(labels, cm):
        say(f"  {l:<18}" + "".join(f"{v:>8}" for v in row))


def main():
    samples = [json.loads(l) for l in open(ROOT / "ml/datasets/synthetic/sms_synthetic_v2.jsonl", encoding="utf-8")]
    train, test = split(samples)

    model = Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=clean_for_classifier, ngram_range=(1, 2),
                                  min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
    ])
    model.fit([s["text"] for s in train], [text_label(s) for s in train])

    say(f"# Category classifier results ({date.today()})")
    say("\nModel: TF-IDF (word 1-2 grams, numbers masked) + Logistic Regression, trained on "
        f"{len(train)} v2 synthetic messages.")

    # ---- (a) synthetic test --------------------------------------------------
    y_true = [text_label(s) for s in test]
    y_pred = [str(p) for p in model.predict([s["text"] for s in test])]
    final_true = [s["category"] for s in test]
    final_pred = [final_category(p, s["text"], s["user_name"]) for p, s in zip(y_pred, test)]
    say(f"\n## Synthetic test ({len(test)} messages)")
    say(f"Text category : accuracy {accuracy_score(y_true, y_pred):.1%}, macro-F1 {f1_score(y_true, y_pred, average='macro'):.1%}")
    say(f"After self-transfer rule: accuracy {accuracy_score(final_true, final_pred):.1%}")

    # ---- (b) real messages ---------------------------------------------------
    real = load_real()
    preds = model.predict([r["text"] for r in real])
    for r, p in zip(real, preds):
        r["pred_text"] = str(p)
        r["pred_final"] = final_category(r["pred_text"], r["text"], r["owner"])

    say("\n## Real hand-labeled messages")
    say("| Batch | n | Text category acc. | Final category acc. (with rule) |")
    say("|---|---|---|---|")
    for b in ["batch1", "batch2", "batch3"]:
        rs = [r for r in real if r["batch"] == b]
        a1 = sum(r["pred_text"] == r["text_category"] for r in rs) / len(rs)
        a2 = sum(r["pred_final"] == r["final_category"] for r in rs) / len(rs)
        say(f"| {b} | {len(rs)} | {a1:.1%} | {a2:.1%} |")
    a1 = sum(r["pred_text"] == r["text_category"] for r in real) / len(real)
    a2 = sum(r["pred_final"] == r["final_category"] for r in real) / len(real)
    mf1 = f1_score([r["final_category"] for r in real], [r["pred_final"] for r in real], average="macro")
    say(f"| **all** | {len(real)} | {a1:.1%} | {a2:.1%} (macro-F1 {mf1:.1%}) |")

    say("\n### Confusion matrix, real messages, final category")
    say("```")
    confusion_table([r["final_category"] for r in real], [r["pred_final"] for r in real])
    say("```")

    say("\n### Every mistake on real messages")
    say("```")
    for r in real:
        if r["pred_final"] != r["final_category"]:
            say(f"[{r['batch']}:{r['line']}] true={r['final_category']!r} pred={r['pred_final']!r}")
            say(f"    {r['text'][:120]}")
    say("```")

    # ---- what did the model learn? (top words per class) ---------------------
    vec, clf = model.named_steps["tfidf"], model.named_steps["clf"]
    vocab = vec.get_feature_names_out()
    say("\n### Strongest words per category (what the model learned)")
    say("```")
    for i, c in enumerate(clf.classes_):
        top = clf.coef_[i].argsort()[-6:][::-1]
        say(f"{c:<20} " + ", ".join(vocab[j] for j in top))
    say("```")

    say("\nTraining label counts: " + ", ".join(f"{k} {v}" for k, v in Counter(text_label(s) for s in train).most_common()))

    out_model = ROOT / "ml/models/category_clf.joblib"
    out_model.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out_model)
    out_md = ROOT / "docs/results/category_classifier.md"
    out_md.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"\nSaved model -> {out_model.relative_to(ROOT)}\nSaved report -> {out_md.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
