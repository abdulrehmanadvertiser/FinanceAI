"""
Build the figures for the report from the saved results (docs/results/*.md),
the datasets and the trained category model. Output: docs/figures/*.png

Needs matplotlib (only for this script):   pip install matplotlib
Run from the project root:                  python ml/training/make_figures.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "docs/results"
OUT = ROOT / "docs/figures"
OUT.mkdir(parents=True, exist_ok=True)

C_REGEX, C_V1, C_V2, C_GREY = "#0ea5e9", "#f59e0b", "#6366f1", "#94a3b8"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 150, "savefig.bbox": "tight"})


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
    print("saved docs/figures/" + name)


def pct(s):
    return float(s.strip().rstrip("%"))


# ---------------------------------------------------------------- 1 pipeline
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.set_xlim(0, 11); ax.set_ylim(0, 4.2); ax.axis("off")

    def box(x, y, w, h, text, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12",
                                    fc=color + "22", ec=color, lw=1.4))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=11, color="#475569", lw=1))

    box(0.1, 2.55, 1.5, 0.9, "Bank / wallet\nSMS", "#64748b")
    box(1.95, 2.55, 1.5, 0.9, "Pre-processing\n(normalise)", "#64748b")
    box(3.85, 3.15, 1.75, 0.75, "Regex extractor\namount · date · TID …", C_REGEX)
    box(3.85, 2.1, 1.75, 0.75, "spaCy NER\nperson · merchant", C_V2)
    box(5.95, 2.55, 1.3, 0.9, "Hybrid\nmerge", "#64748b")
    box(7.6, 2.55, 1.6, 0.9, "Category classifier\n+ self-transfer rule", "#10b981")
    box(9.5, 2.55, 1.4, 0.9, "SQLite\ndatabase", "#0f172a")
    arrow(1.6, 3.0, 1.95, 3.0); arrow(3.45, 3.0, 3.85, 3.5); arrow(3.45, 3.0, 3.85, 2.45)
    arrow(5.6, 3.5, 5.95, 3.1); arrow(5.6, 2.45, 5.95, 2.9); arrow(7.25, 3.0, 7.6, 3.0); arrow(9.2, 3.0, 9.5, 3.0)

    box(0.1, 0.35, 1.9, 0.9, "Question\n(English / Roman Urdu)", "#64748b")
    box(2.4, 0.35, 1.9, 0.9, "Intent classifier\n(word + char n-grams)", "#ec4899")
    box(4.7, 0.35, 1.9, 0.9, "Query parser\nperiod · category · payee", "#ec4899")
    box(7.0, 0.35, 2.0, 0.9, "Answer computed\nfrom the database", "#10b981")
    box(9.4, 0.35, 1.5, 0.9, "Dashboard &\nchat (React)", "#64748b")
    arrow(2.0, 0.8, 2.4, 0.8); arrow(4.3, 0.8, 4.7, 0.8); arrow(6.6, 0.8, 7.0, 0.8); arrow(9.0, 0.8, 9.4, 0.8)
    arrow(10.2, 2.55, 8.4, 1.25)
    ax.text(0.1, 4.0, "A. SMS → transaction", fontweight="bold")
    ax.text(0.1, 1.5, "B. Question → answer", fontweight="bold")
    save(fig, "fig1_pipeline.png")


# ------------------------------------------------------- 2/3 extraction
def fig_extraction():
    text = (RES / "extraction_comparison.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (batch\d): ([^|]+)\| (\d+) \| ([\d.]+)% \| ([\d.]+)% ± ([\d.]+)% \| ([\d.]+)% ± ([\d.]+)% \|$", text, re.M)
    labels = [f"{b}\n{d.split('(')[0].strip()}" for b, d, *_ in rows]
    rx = [float(r[3]) for r in rows]
    v1, v1e = [float(r[4]) for r in rows], [float(r[5]) for r in rows]
    v2, v2e = [float(r[6]) for r in rows], [float(r[7]) for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4))
    x = range(len(rows)); w = 0.26
    ax.bar([i - w for i in x], rx, w, label="Regex", color=C_REGEX)
    ax.bar(list(x), v1, w, yerr=v1e, capsize=3, label="NER v1 (mean ± std, 3 seeds)", color=C_V1)
    ax.bar([i + w for i in x], v2, w, yerr=v2e, capsize=3, label="NER v2 (mean ± std, 3 seeds)", color=C_V2)
    ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Field accuracy (%)"); ax.set_ylim(0, 112)
    ax.set_title("Extraction accuracy on real, hand-labelled SMS")
    ax.legend(fontsize=8, loc="lower left")
    save(fig, "fig2_extraction_comparison.png")

    block = text.split("batch3 -")[1]
    fields = ["amount", "date", "time", "txn_id", "channel"]
    vals = {}
    for name in ["regex", "NER v1", "NER v2"]:
        m = re.search(rf"^\s+{re.escape(name)}\s+(.+)$", block, re.M)
        vals[name] = [pct(v) for v in m.group(1).split()]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for k, (name, col) in enumerate([("regex", C_REGEX), ("NER v1", C_V1), ("NER v2", C_V2)]):
        ax.bar([i + (k - 1) * w for i in range(5)], vals[name], w, label=name, color=col)
    ax.set_xticks(range(5)); ax.set_xticklabels(fields)
    ax.set_ylabel("Accuracy (%)"); ax.set_ylim(0, 112)
    ax.set_title("Easypaisa (format never seen in training): accuracy per field")
    ax.legend(fontsize=8)
    save(fig, "fig3_extraction_unseen_per_field.png")


# ----------------------------------------------------- 4 category confusion
def fig_confusion():
    try:
        import joblib
        sys.path.insert(0, str(ROOT / "backend"))
        from app.nlp.categorizer import final_category
        model = joblib.load(ROOT / "ml/models/category_clf.joblib")
    except Exception as e:                        # model not trained on this machine
        print("skip fig4 (", e, ")")
        return
    texts, y_true, y_pred = {}, [], []
    for line in open(ROOT / "ml/datasets/real/real_categories_gold.jsonl", encoding="utf-8"):
        g = json.loads(line)
        if g["batch"] not in texts:
            texts[g["batch"]] = (ROOT / f"ml/datasets/real/real_sms_{g['batch']}_anonymized.txt").read_text(encoding="utf-8").splitlines()
        t = texts[g["batch"]][g["line"] - 1]
        y_true.append(g["final_category"])
        y_pred.append(final_category(str(model.predict([t])[0]), t, g["owner"]))
    labels = sorted(set(y_true) | set(y_pred))
    idx = {l: i for i, l in enumerate(labels)}
    m = [[0] * len(labels) for _ in labels]
    for t, p in zip(y_true, y_pred):
        m[idx[t]][idx[p]] += 1
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.imshow(m, cmap="Blues")
    for i in range(len(labels)):
        for j in range(len(labels)):
            if m[i][j]:
                ax.text(j, i, m[i][j], ha="center", va="center", color="white" if m[i][j] > 6 else "#0f172a")
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, rotation=40, ha="right", fontsize=8)
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlabel("Predicted"); ax.set_ylabel("True")
    acc = sum(a == b for a, b in zip(y_true, y_pred)) / len(y_true)
    ax.set_title(f"Category classifier on 50 real SMS (accuracy {acc:.0%})")
    save(fig, "fig4_category_confusion.png")


# ------------------------------------------------------------- 5 intents
def fig_intents():
    text = (RES / "intent_classifier.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (word[^|]*) \| ([\d.]+)% \| ([\d.]+)% \|$", text, re.M)
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    names = [r[0] for r in rows]
    ax.bar(names, [float(r[1]) for r in rows], color=[C_GREY, "#ec4899"], width=0.5)
    for i, r in enumerate(rows):
        ax.text(i, float(r[1]) + 1.5, r[1] + "%", ha="center")
    ax.set_ylim(0, 105); ax.set_ylabel("Test accuracy (%)")
    ax.set_title("Assistant intent classifier: effect of\ncharacter n-grams on Roman Urdu")
    save(fig, "fig5_intent_features.png")


# ------------------------------------------------------ 6 rough stress test
def fig_rough():
    def heldout(name):
        t = (RES / name).read_text(encoding="utf-8")
        r = re.search(r"^\| heldout \| (\d+) \| ([\d.]+)% \| ([\d.]+)% \| ([\d.]+)% \| (\d+) \| (\d+) \| (\d+) \|$", t, re.M)
        return [float(r.group(i)) for i in (2, 3, 4)], [int(r.group(i)) for i in (5, 6, 7)]
    files = [("before", "assistant_rough_eval_before.md"), ("after", "assistant_rough_eval_after.md")]
    if not all((RES / f).exists() for _, f in files):
        print("skip fig6 (rough eval files missing)")
        return
    (b_acc, b_out), (a_acc, a_out) = heldout(files[0][1]), heldout(files[1][1])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.6))
    x = range(3); w = 0.35
    ax1.bar([i - w / 2 for i in x], b_acc, w, label="before", color=C_GREY)
    ax1.bar([i + w / 2 for i in x], a_acc, w, label="after", color="#ec4899")
    ax1.set_xticks(list(x)); ax1.set_xticklabels(["intent", "period", "category"]); ax1.set_ylim(0, 110)
    ax1.set_ylabel("Accuracy (%)"); ax1.set_title("34 held-out rough questions"); ax1.legend(fontsize=8)
    ax2.bar([i - w / 2 for i in x], b_out, w, label="before", color=C_GREY)
    ax2.bar([i + w / 2 for i in x], a_out, w, label="after", color="#ec4899")
    ax2.set_xticks(list(x)); ax2.set_xticklabels(["answered\ncorrectly", "refused\n(safe)", "wrong\nanswer"])
    ax2.set_ylabel("Questions"); ax2.set_title("What the user would see"); ax2.legend(fontsize=8)
    save(fig, "fig6_assistant_rough_test.png")


# ------------------------------------------------------------ 7 dataset
def fig_dataset():
    syn = [json.loads(l) for l in open(ROOT / "ml/datasets/synthetic/sms_synthetic_v2.jsonl", encoding="utf-8")]
    cats = Counter(s["category"] for s in syn).most_common()
    origin = Counter(s["template_source"] for s in syn)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [2, 1]})
    ax1.barh([c for c, _ in cats][::-1], [n for _, n in cats][::-1], color=C_V2)
    ax1.set_xlabel("Messages"); ax1.set_title(f"Synthetic data v2: {len(syn)} messages by category")
    batches = {"JazzCash\n+ bank": 20, "Meezan\n+ Telenor": 23, "Easypaisa": 7}
    ax2.bar(list(batches), list(batches.values()), color=[C_REGEX, C_V1, "#10b981"])
    for i, v in enumerate(batches.values()):
        ax2.text(i, v + 0.5, v, ha="center")
    ax2.set_title("Real anonymised SMS (test only)"); ax2.tick_params(axis="x", labelsize=8)
    fig.text(0.01, -0.03, f"Synthetic origin: {origin['real_format']} from real formats, "
             f"{origin['synthetic_format']} from invented formats", fontsize=8, color="#475569")
    save(fig, "fig7_datasets.png")


if __name__ == "__main__":
    fig_pipeline(); fig_extraction(); fig_confusion(); fig_intents(); fig_rough(); fig_dataset()
