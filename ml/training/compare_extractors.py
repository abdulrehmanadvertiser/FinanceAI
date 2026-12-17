"""
Fair comparison: regex vs NER (v1, v2) on the REAL hand-labeled messages.

Both methods are judged with the SAME metric: field-level accuracy on
amount, date, time, txn_id and channel. NER output is converted to values
with the same normalizers the regex uses (preprocess.py), so we compare what
the app would actually store. A field that is absent in the SMS counts as
correct only if the method also returns nothing.

NER numbers are mean +- standard deviation over the trained seeds.
Results are printed and saved to docs/results/extraction_comparison.md

Run from the project root:  python ml/training/compare_extractors.py
"""
import json
import re
import statistics
import sys
from datetime import date
from pathlib import Path

import spacy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
import app.nlp.tokenizer  # noqa: E402,F401
from app.nlp.regex_extractor import extract  # noqa: E402
from app.nlp.preprocess import parse_amount, parse_date, parse_time, normalize_channel  # noqa: E402

FIELDS = ["amount", "date", "time", "txn_id", "channel"]
BATCHES = [
    ("batch1", "JazzCash + bank (formats used since v1)"),
    ("batch2", "Meezan + Telenor (unseen by v1, used by v2)"),
    ("batch3", "Easypaisa (unseen by ALL versions)"),
]


def load_batch(name):
    folder = ROOT / "ml/datasets/real"
    texts = (folder / f"real_sms_{name}_anonymized.txt").read_text(encoding="utf-8").splitlines()
    gold = [json.loads(l) for l in open(folder / f"real_sms_{name}_gold.jsonl", encoding="utf-8")]
    return [(texts[g["line"] - 1], g) for g in gold]


def ner_values(nlp, text):
    first = {}
    for ent in nlp(text).ents:
        first.setdefault(ent.label_, ent.text)
    digits = re.sub(r"\D", "", first.get("TXN_ID", ""))
    return {
        "amount": parse_amount(first["AMOUNT"]) if "AMOUNT" in first else None,
        "date": parse_date(first["DATE"]) if "DATE" in first else None,
        "time": parse_time(first["TIME"].rstrip(".,")) if "TIME" in first else None,
        "txn_id": digits or None,
        "channel": normalize_channel(first.get("CHANNEL")),
    }


def same(field, pred, gold):
    if gold is None or pred is None:
        return gold is None and pred is None
    if field == "amount":
        return abs(pred - gold) < 0.005
    if field == "time":
        return pred[:5] == gold[:5]
    return pred == gold


def accuracy(predict, rows):
    """Average over FIELDS of the share of messages where the field is right."""
    per_field = {f: sum(same(f, predict(t)[f], g[f]) for t, g in rows) / len(rows) for f in FIELDS}
    return sum(per_field.values()) / len(FIELDS), per_field


def main():
    models = {}
    for version in ["v1", "v2"]:
        paths = sorted(ROOT.glob(f"ml/models/ner_{version}_seed*/model-best"))
        if paths:
            models[version] = [spacy.load(p) for p in paths]

    lines = [f"# Extraction comparison ({date.today()})", "",
             "Field accuracy averaged over: " + ", ".join(FIELDS) + ". NER = mean ± std over seeds.", "",
             "| Real test batch | n | Regex v2 | " + " | ".join(f"NER {v} ({len(m)} seeds)" for v, m in models.items()) + " |",
             "|---|---|---|" + "---|" * len(models)]
    detail = []
    for name, desc in BATCHES:
        rows = load_batch(name)
        rx, rx_fields = accuracy(lambda t: extract(t).to_dict(), rows)
        cells = [f"{rx:.1%}"]
        detail.append(f"\n{name} - {desc}  (n={len(rows)})")
        detail.append(f"  {'method':<12}" + "".join(f"{f:>9}" for f in FIELDS))
        detail.append(f"  {'regex':<12}" + "".join(f"{rx_fields[f]:>9.0%}" for f in FIELDS))
        for version, nlps in models.items():
            scores, fields = [], {f: [] for f in FIELDS}
            for nlp in nlps:
                acc, pf = accuracy(lambda t: ner_values(nlp, t), rows)
                scores.append(acc)
                for f in FIELDS:
                    fields[f].append(pf[f])
            sd = statistics.stdev(scores) if len(scores) > 1 else 0.0
            cells.append(f"{statistics.mean(scores):.1%} ± {sd:.1%}")
            detail.append(f"  {'NER ' + version:<12}" + "".join(f"{statistics.mean(fields[f]):>9.0%}" for f in FIELDS))
        lines.append(f"| {name}: {desc} | {len(rows)} | " + " | ".join(cells) + " |")

    report = "\n".join(lines) + "\n\nPer-field detail (NER = mean over seeds):\n```" + "\n".join(detail) + "\n```\n"
    print(report)
    out = ROOT / "docs/results/extraction_comparison.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"Saved -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
