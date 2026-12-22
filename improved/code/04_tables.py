"""04_tables.py: Table 1 (count, mean, std, Pearson correlations with stars), Table 2 layout and the Figure 1
correlation, from the score files of 03_scores.py. Functions are reused by 05_check_printed.py.

Stars: * p < 0.05, ** p < 0.01, *** p < 0.001 (two-sided test of a Pearson correlation; the paper prints no
legend, this convention gives the printed stars, see out/checks.txt). Std: sample std (n - 1).
Run: python3 -I code/04_tables.py [--outdir out]
"""
import argparse, os
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def stars(p):
    return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""


def summary(df, models):
    rows = {"count": df[models].count(), "mean": df[models].mean(), "std": df[models].std(ddof=1)}
    return pd.DataFrame(rows).T


def corr_table(df, models):
    out = pd.DataFrame(index=models, columns=models, dtype=object)
    for a in models:
        for b in models:
            if a == b:
                out.loc[a, b] = "1.0***"
            else:
                x = df[[a, b]].dropna()
                r, p = stats.pearsonr(x[a], x[b])
                out.loc[a, b] = f"{r:.4f}{stars(p)}"
    return out


def figure1_corr(medium):
    x = medium[["expert", "combined"]].dropna()
    return stats.pearsonr(x["expert"], x["combined"])[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=os.path.join(ROOT, "out"))
    ap.add_argument("--models", default="GLM,InternLM,GPT-4")
    a = ap.parse_args()
    models = a.models.split(",")
    fine = pd.read_csv(os.path.join(a.outdir, "scores_fine.tsv"), sep="\t", index_col=0)
    med = pd.read_csv(os.path.join(a.outdir, "scores_medium.tsv"), sep="\t", index_col=0, dtype={0: str})
    lines = ["Table 1", "Fine categories", summary(fine, models).round(4).to_string(), corr_table(fine, models).to_string(),
             "Medium categories", summary(med, models).round(4).to_string(), corr_table(med, models).to_string()]
    if "expert" in med.columns:
        lines += [f"Figure 1 correlation, expert against combined, medium categories: {figure1_corr(med):.4f}"]
    t2 = med[[c for c in ["expert"] + models + ["combined"] if c in med.columns]].round(4)
    t2.to_csv(os.path.join(a.outdir, "table2.tsv"), sep="\t")
    open(os.path.join(a.outdir, "table1.txt"), "w").write("\n\n".join(lines) + "\n")
    print(f"wrote {a.outdir}/table1.txt and table2.tsv")


if __name__ == "__main__":
    main()
