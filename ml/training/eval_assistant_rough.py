"""
Stress test of the whole assistant "understanding" step on rough, real-style
questions (ml/datasets/assistant/rough_questions.jsonl, 102 questions).

For each question we check three things separately:
  intent    - did the ML classifier understand WHAT is asked?
  period    - did the parser get WHEN right (today / last week / November ...)?
  category  - did the parser get WHICH category right (food, petrol, bills ...)?
and the outcome a user would see:
  correct   - right intent and confident enough to answer
  refused   - confidence too low, asked to rephrase (safe)
  WRONG     - answered with the wrong intent (the bad case)

Run from the project root:  python ml/training/eval_assistant_rough.py [--tag before|after]
"""
import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.nlp.query_parser import extract_category, extract_period  # noqa: E402
from app.services.assistant import MIN_CONFIDENCE, classify, _intent_model  # noqa: E402

TODAY = date(2026, 12, 17)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="current")
    args = ap.parse_args()
    _intent_model.cache_clear()
    rows = [json.loads(l) for l in open(ROOT / "ml/datasets/assistant/rough_questions.jsonl", encoding="utf-8")]

    results = []
    for r in rows:
        intent, conf = classify(r["text"])
        p = extract_period(r["text"], TODAY)
        plabel = p["label"] if p else None
        cat = extract_category(r["text"])
        ok_i = intent == r["intent"]
        outcome = "refused" if conf < MIN_CONFIDENCE else ("correct" if ok_i else "WRONG")
        results.append({**r, "pred_intent": intent, "conf": conf, "pred_period": plabel, "pred_cat": cat,
                        "ok_intent": ok_i,
                        "ok_period": None if r["period"] == "*" else plabel == r["period"],
                        "ok_cat": None if r["category"] == "*" else cat == r["category"],
                        "outcome": outcome})

    lines = [f"# Assistant stress test on rough questions [{args.tag}] ({date.today()})", "",
             "| Split | n | Intent acc. | Period acc. | Category acc. | Answered correctly | Refused (safe) | WRONG answer |",
             "|---|---|---|---|---|---|---|---|"]
    for split in ["train", "heldout", "all"]:
        rs = [x for x in results if split == "all" or x["split"] == split]
        def acc(key):
            v = [x[key] for x in rs if x[key] is not None]
            return f"{sum(v) / len(v):.1%}"
        oc = Counter(x["outcome"] for x in rs)
        lines.append(f"| {split} | {len(rs)} | {acc('ok_intent')} | {acc('ok_period')} | {acc('ok_cat')} | "
                     f"{oc['correct']} | {oc['refused']} | {oc['WRONG']} |")
    lines += ["", "Note: the 'train' split may be used for training; judge improvements on 'heldout' only.",
              "", "## Problems", "```"]
    for x in results:
        probs = []
        if not x["ok_intent"]:
            probs.append(f"intent {x['pred_intent']} ({x['conf']:.0%}) should be {x['intent']} -> {x['outcome']}")
        if x["ok_period"] is False:
            probs.append(f"period {x['pred_period']} should be {x['period']}")
        if x["ok_cat"] is False:
            probs.append(f"category {x['pred_cat']} should be {x['category']}")
        if probs:
            lines.append(f"[{x['split']:<7}] {x['text']!r}: " + "; ".join(probs))
    lines.append("```")
    report = "\n".join(lines)
    print(report)
    out = ROOT / f"docs/results/assistant_rough_eval_{args.tag}.md"
    out.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
