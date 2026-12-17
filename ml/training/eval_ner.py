"""
Evaluate the trained spaCy NER model.

Reports precision / recall / F1 for every entity label on:
  test       - 304 held-out synthetic messages (same formats as training)
  real       - 20 REAL anonymized JazzCash/bank messages (formats used in templates)
  real2      - 23 REAL Meezan Bank + Telenor messages (formats NEVER seen)
  real3      - 7 REAL Easypaisa messages (held out for the next model version)
  challenge  - 3 messages in formats the model has NEVER seen

  precision = of the entities the model found, how many were correct
  recall    = of the entities that really exist, how many the model found
  F1        = harmonic mean of the two

Run from the project root:
    python ml/training/eval_ner.py --version v2 --model ml/models/ner_v2_seed1/model-best
"""
import argparse
import sys
from pathlib import Path

import spacy
from spacy.tokens import DocBin
from spacy.training import Example

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
import app.nlp.tokenizer  # noqa: E402,F401  (registers our custom tokenizer)



def evaluate(nlp, name, data_dir):
    gold_docs = list(DocBin().from_disk(data_dir / f"{name}.spacy").get_docs(nlp.vocab))
    examples = [Example(nlp(d.text), d) for d in gold_docs]
    scores = nlp.evaluate([Example(nlp.make_doc(d.text), d) for d in gold_docs])
    print(f"\n=== {name.upper()}: {len(gold_docs)} messages ===")
    print(f"{'label':<10}{'P':>8}{'R':>8}{'F1':>8}")
    for label, s in sorted(scores["ents_per_type"].items()):
        print(f"{label:<10}{s['p']:>8.1%}{s['r']:>8.1%}{s['f']:>8.1%}")
    print(f"{'OVERALL':<10}{scores['ents_p']:>8.1%}{scores['ents_r']:>8.1%}{scores['ents_f']:>8.1%}")
    return examples


def show(examples, limit=None):
    for ex in examples[:limit]:
        pred = {(e.start_char, e.end_char, e.label_) for e in ex.predicted.ents}
        gold = {(e.start_char, e.end_char, e.label_) for e in ex.reference.ents}
        print(f"\n  {ex.reference.text}")
        for s, e, lab in sorted(pred | gold):
            mark = "OK  " if (s, e, lab) in pred & gold else ("MISS" if (s, e, lab) in gold else "WRONG")
            print(f"    {mark} {lab:<9} {ex.reference.text[s:e]!r}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=["v1", "v2"], default="v2")
    ap.add_argument("--model", default=None, help="default: ml/models/ner_<version>_seed1/model-best")
    args = ap.parse_args()
    data_dir = ROOT / "ml" / "datasets" / "ner" / args.version
    nlp = spacy.load(args.model or ROOT / f"ml/models/ner_{args.version}_seed1/model-best")
    for name in ["test", "real", "real2", "real3"]:
        evaluate(nlp, name, data_dir)
    print("\nPer-entity view of the unseen formats (OK / MISS = not found / WRONG = wrong span or label):")
    show(evaluate(nlp, "challenge", data_dir))
