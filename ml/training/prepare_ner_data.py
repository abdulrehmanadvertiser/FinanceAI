"""
Convert the labeled JSONL data into spaCy's binary training format (.spacy).

  synthetic (3000) --> split 80 / 10 / 10 --> train.spacy / dev.spacy / test.spacy
  real hand-labeled batch 1 (20, JazzCash) --> real.spacy       (never trained on)
  real batch 2 (23, Meezan, unseen format)  --> real2.spacy      (never trained on)
  real batch 3 (7, Easypaisa, unseen)       --> real3.spacy      (never trained on)
  unseen-format challenge (3)             --> challenge.spacy   (never trained on)

The split is STRATIFIED by template: every message format appears in train,
dev and test in the same proportion. Fixed seed = same split every time.

Run from the project root:  python ml/training/prepare_ner_data.py
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

from spacy.tokens import DocBin

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.nlp.tokenizer import blank_nlp      # noqa: E402

OUT = ROOT / "ml" / "datasets" / "ner"
nlp = blank_nlp()


def to_docbin(records):
    db = DocBin()
    for r in records:
        doc = nlp.make_doc(r["text"])
        spans = []
        for start, end, label in r["entities"]:
            span = doc.char_span(start, end, label=label)
            if span is None:   # label does not line up with token boundaries
                raise ValueError(f"Misaligned {label} {r['text'][start:end]!r} in: {r['text']}")
            spans.append(span)
        doc.ents = spans
        db.add(doc)
    return db


def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def main(seed=42):
    synthetic = read_jsonl(ROOT / "ml/datasets/synthetic/sms_synthetic.jsonl")
    by_template = defaultdict(list)
    for r in synthetic:
        by_template[r["template_id"]].append(r)

    rng = random.Random(seed)
    train, dev, test = [], [], []
    for recs in by_template.values():
        rng.shuffle(recs)
        n = len(recs)
        a, b = int(n * 0.8), int(n * 0.9)
        train += recs[:a]; dev += recs[a:b]; test += recs[b:]

    real = read_jsonl(ROOT / "ml/datasets/real/real_sms_batch1_ner_gold.jsonl")
    # Batch 2 = Meezan Bank + Telenor: formats the system has NEVER seen. Test only.
    real2 = read_jsonl(ROOT / "ml/datasets/real/real_sms_batch2_ner_gold.jsonl")
    # Batch 3 = Easypaisa (ATM, card, Raast): held out to test the NEXT model version.
    real3 = read_jsonl(ROOT / "ml/datasets/real/real_sms_batch3_ner_gold.jsonl")
    challenge = read_jsonl(ROOT / "ml/datasets/challenge/unseen_formats_ner_gold.jsonl")

    OUT.mkdir(parents=True, exist_ok=True)
    for name, recs in [("train", train), ("dev", dev), ("test", test),
                       ("real", real), ("real2", real2), ("real3", real3),
                       ("challenge", challenge)]:
        to_docbin(recs).to_disk(OUT / f"{name}.spacy")
        print(f"{name:<10} {len(recs):>5} docs -> {(OUT / f'{name}.spacy').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
