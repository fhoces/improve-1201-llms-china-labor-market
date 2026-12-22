"""03_scores.py: labels to occupation scores and category averages.

Steps (PDF pp. 9-10 and 12):
  1. label to points: E1 1, E2 0.5, E3 0.5, E0 0 (switch --weights E0,E1,E2,E3)
  2. per model and fine occupation: mean over the runs (8 in the paper)
  3. per model: share of occupations whose most frequent label holds more than half of the runs (Table 5)
  4. combined score: mean of the model scores; blank, with a warning, for an occupation that lacks one of the models
  5. drop large categories 1, 7, 8 (switch --exclude-large)
  6. averages up the hierarchy: direct (each level = mean of its fine occupations; default, because the bars of
     Figure 10 equal the printed medium scores weighted by their numbers of fine occupations, out/checks.txt) or
     chained (small = mean of fine, medium = mean of small, large = mean of medium) (switch --agg)
  7. expert scores (optional --expert file: medium, expert, score): mean per medium category
Inputs: one or more labels files (02_label.py), hierarchy (01_ocd.py). Occupations found in only one of the two are
counted in a warning. Outputs: <outdir>/scores_fine.tsv, scores_small.tsv,
scores_medium.tsv, scores_large.tsv, consistency.tsv, consistency_fine.tsv.
"""
import argparse, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def read(path, **kw):
    """Read a tab file; a first line starting with MADE UP (test files) is skipped."""
    skip = 1 if open(path, encoding="utf-8").readline().startswith("MADE UP") else 0
    return pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False, skiprows=skip, **kw)


def fine_scores(labels, weights):
    pts = {"E0": weights[0], "E1": weights[1], "E2": weights[2], "E3": weights[3]}
    lab = labels.copy()
    lab["points"] = lab["label"].map(pts)
    bad = lab["points"].isna().sum()
    if bad:
        print(f"warning: {bad} answers with no readable label are left out of the means")
    s = lab.dropna(subset=["points"]).groupby(["fine", "model"])["points"].mean().unstack("model")
    return s


def consistency(labels):
    lab = labels[labels["label"] != ""]
    g = lab.groupby(["model", "fine"])["label"]
    top = g.agg(lambda x: x.value_counts().iloc[0])
    n = g.size()
    flag = (top > n / 2).rename("consistent")
    share = flag.groupby("model").mean()
    return share.rename("share_more_than_half_consistent").reset_index(), flag.reset_index()


def aggregate(fine, hier, models, agg):
    f = fine.join(hier.set_index("fine")[["small", "medium", "large"]], how="inner")
    out = {}
    if agg == "direct":
        for lvl in ("small", "medium", "large"):
            out[lvl] = f.groupby(lvl)[models].mean()
    else:
        out["small"] = f.groupby("small")[models].mean()
        sm = out["small"].copy()
        sm["medium"] = [c[:4] for c in sm.index]
        out["medium"] = sm.groupby("medium")[models].mean()
        md = out["medium"].copy()
        md["large"] = [c[0] for c in md.index]
        out["large"] = md.groupby("large")[models].mean()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", nargs="+", default=[os.path.join(ROOT, "out", "labels.tsv")])
    ap.add_argument("--hierarchy", default=os.path.join(ROOT, "out", "ocd_hierarchy_draft.tsv"))
    ap.add_argument("--expert")
    ap.add_argument("--weights", default="0,1,0.5,0.5")
    ap.add_argument("--exclude-large", default="1,7,8")
    ap.add_argument("--agg", choices=["chained", "direct"], default="direct")
    ap.add_argument("--outdir", default=os.path.join(ROOT, "out"))
    a = ap.parse_args()

    labels = pd.concat([read(p) for p in a.labels], ignore_index=True)
    dup = labels.duplicated(["fine", "model", "run"]).sum()
    if dup:
        sys.exit(f"stopped: {dup} labels repeat an occupation, model and run already read")
    hier = read(a.hierarchy)
    w = [float(x) for x in a.weights.split(",")]
    excl = set(x for x in a.exclude_large.split(",") if x)
    labels = labels[~labels["fine"].str[0].isin(excl)]
    hier = hier[~hier["large"].isin(excl)]

    fine = fine_scores(labels, w)
    models = list(fine.columns)
    fine["combined"] = fine[models].mean(axis=1, skipna=False)
    known, scored = set(hier["fine"]), set(fine.index)
    for n, what in ((len(scored - known), "labelled occupations are not in the hierarchy and are left out of the category means"),
                    (len(known - scored), "occupations of the hierarchy have no readable label"),
                    (int(fine["combined"].isna().sum()), "occupations lack a readable label from one of the models: no combined score")):
        if n:
            print(f"warning: {n} {what}")
    cols = models + ["combined"]
    levels = aggregate(fine, hier, cols, a.agg)
    if a.expert:
        ex = read(a.expert)
        ex["score"] = ex["score"].astype(float)
        levels["medium"] = levels["medium"].join(ex.groupby("medium")["score"].mean().rename("expert"), how="left")
        # experts scored medium categories; their large score is the mean of the medium scores (Figure 11 equals
        # the mean of the printed medium expert scores, out/checks.txt)
        em = levels["medium"]["expert"].groupby([c[0] for c in levels["medium"].index]).mean()
        levels["large"] = levels["large"].join(em.rename("expert"), how="left")
    os.makedirs(a.outdir, exist_ok=True)
    fine.to_csv(os.path.join(a.outdir, "scores_fine.tsv"), sep="\t")
    for lvl, df in levels.items():
        df.to_csv(os.path.join(a.outdir, f"scores_{lvl}.tsv"), sep="\t")
    share, flag = consistency(labels)
    share.to_csv(os.path.join(a.outdir, "consistency.tsv"), sep="\t", index=False)
    flag.to_csv(os.path.join(a.outdir, "consistency_fine.tsv"), sep="\t", index=False)
    print(f"fine occupations scored: {len(fine)}; medium categories: {len(levels['medium'])}; models: {', '.join(models)}")


if __name__ == "__main__":
    main()
