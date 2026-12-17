"""
Train the NER model for each data version with several random seeds.

Why several seeds?  A neural network starts from random weights, so two
trainings on the SAME data can give different models. On familiar formats
they all score ~100%, but on unseen formats they can differ a lot (we saw
66% vs 30% on Easypaisa). Training 3 times and reporting mean +- std tells us
whether an improvement is real or just luck.

Steps for every version:  generate data -> prepare .spacy files -> train seeds
Models are saved to ml/models/ner_<version>_seed<k>/  (git-ignored).

Run from the project root (takes ~15-30 minutes on a laptop CPU):
    python ml/training/train_ner_versions.py
    python ml/training/train_ner_versions.py --versions v2 --seeds 1
    python ml/training/train_ner_versions.py --force        (retrain existing models)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(cmd):
    print("\n$ " + " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], cwd=ROOT, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--versions", nargs="+", default=["v1", "v2"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    py = sys.executable
    for version in args.versions:
        run([py, "ml/datagen/generate_sms.py", "--version", version])
        run([py, "ml/training/prepare_ner_data.py", "--version", version])
        data = f"ml/datasets/ner/{version}"
        for seed in args.seeds:
            out = ROOT / f"ml/models/ner_{version}_seed{seed}"
            if (out / "model-best").exists() and not args.force:
                print(f"\n= {out.name} already trained, skipping (use --force to retrain)")
                continue
            t0 = time.time()
            run([py, "-m", "spacy", "train", "ml/training/ner.cfg",
                 "--output", out, "--code", "backend/app/nlp/tokenizer.py",
                 "--paths.train", f"{data}/train.spacy", "--paths.dev", f"{data}/dev.spacy",
                 "--system.seed", seed])
            print(f"= {out.name} done in {time.time() - t0:.0f}s")
    print("\nAll trainings finished. Next:  python ml/training/compare_extractors.py")


if __name__ == "__main__":
    main()
