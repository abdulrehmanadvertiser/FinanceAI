"""
Evaluate the regex extractor.

  1. On the 3,000 synthetic messages (labels come from the generator).
  2. On the REAL anonymized messages (labels written by hand in *_gold.jsonl).

Metric: field-level accuracy = correct values / messages, for each field.
Run from the project root:  python ml/training/eval_regex_extractor.py
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.nlp.regex_extractor import extract                 # noqa: E402
from app.nlp.preprocess import normalize_channel            # noqa: E402

FIELDS = ["amount", "date", "time", "txn_id", "channel", "direction"]


def same(field, pred, gold):
    if gold is None and pred is None:
        return True
    if pred is None or gold is None:
        return False
    if field in ("amount", "balance"):
        return abs(pred - gold) < 0.005
    if field == "time":                      # compare HH:MM (some SMS have no seconds)
        return pred[:5] == gold[:5]
    return pred == gold


def report(title, rows):
    """rows: list of (text, gold_dict, source_name)"""
    correct, errors = Counter(), defaultdict(list)
    fields = FIELDS + (["balance"] if any("balance" in g for _, g, _ in rows) else [])
    for text, gold, src in rows:
        pred = extract(text).to_dict()
        for f in fields:
            if same(f, pred[f], gold.get(f)):
                correct[f] += 1
            else:
                errors[f].append((src, gold.get(f), pred[f], text))
    n = len(rows)
    print(f"\n=== {title}: {n} messages ===")
    print(f"{'field':<10}{'correct':>9}{'accuracy':>10}")
    for f in fields:
        print(f"{f:<10}{correct[f]:>9}{correct[f] / n:>10.1%}")
    all_ok = sum(1 for text, gold, _ in rows
                 if all(same(f, extract(text).to_dict()[f], gold.get(f)) for f in fields))
    print(f"{'ALL fields':<10}{all_ok:>9}{all_ok / n:>10.1%}")
    for f, errs in errors.items():
        print(f"\n  Errors in '{f}' ({len(errs)}), first 3:")
        for src, g, p, t in errs[:3]:
            print(f"    [{src}] gold={g!r} pred={p!r}\n      {t}")


def synthetic_rows(version):
    path = ROOT / f"ml/datasets/synthetic/sms_synthetic_{version}.jsonl"
    for line in open(path, encoding="utf-8"):
        s = json.loads(line)
        f = s["fields"]
        txn_id = next((s["text"][a:b] for a, b, lab in s["entities"] if lab == "TXN_ID"), None)
        gold = {
            "amount": f["amount"], "date": f["date"], "time": f["time"],
            "txn_id": txn_id, "channel": normalize_channel(f["channel"]),
            "direction": "credit" if "received" in s["template_id"] else "debit",
        }
        yield s["text"], gold, s["template_id"]


def real_rows(gold_file):
    texts = (gold_file.parent / gold_file.name.replace("_gold.jsonl", "_anonymized.txt")) \
        .read_text(encoding="utf-8").splitlines()
    for line in open(gold_file, encoding="utf-8"):
        g = json.loads(line)
        yield texts[g["line"] - 1], g, f"{gold_file.stem}:{g['line']}"


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=["v1", "v2"], default="v2", help="which synthetic set")
    args = ap.parse_args()
    report(f"SYNTHETIC {args.version}", list(synthetic_rows(args.version)))
    folder = ROOT / "ml/datasets/real"
    for gold_file in sorted(folder.glob("real_sms_batch*_gold.jsonl")):
        if "_ner_" in gold_file.name:
            continue
        report(f"REAL {gold_file.stem}", list(real_rows(gold_file)))
