"""
Re-create every trained model from the data in this repository.
Trained models are NOT stored in Git (they are large and can be rebuilt), so a
fresh clone must run this once before starting the backend.

Run from the project root, with the virtual environment active:
    python ml/train_all.py            # what the app needs (~2-5 minutes)
    python ml/train_all.py --full     # + every NER version and seed used in the report (~15-30 minutes)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def step(title, args):
    print(f"\n=== {title} ===", flush=True)
    t = time.time()
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)
    print(f"--- done in {time.time() - t:.0f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="also train NER v1 and seeds 2-3 (for the report tables)")
    full = ap.parse_args().full

    step("1/4 Synthetic SMS data (v1 + v2)", ["ml/datagen/generate_sms.py", "--version", "v1"])
    subprocess.run([sys.executable, "ml/datagen/generate_sms.py", "--version", "v2"], cwd=ROOT, check=True)
    if full:
        step("2/4 NER models: v1 and v2, seeds 1-3", ["ml/training/train_ner_versions.py"])
    else:
        step("2/4 NER model used by the app (v2, seed 1)",
             ["ml/training/train_ner_versions.py", "--versions", "v2", "--seeds", "1"])
    step("3/4 Category classifier", ["ml/training/train_category_clf.py"])
    step("4/4 Assistant intent classifier", ["ml/training/train_intent_clf.py"])
    print("\nAll models trained. Start the backend:  uvicorn app.main:app --reload --app-dir backend")


if __name__ == "__main__":
    main()
