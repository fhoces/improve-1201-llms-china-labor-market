"""run_test.py: execution test on MADE-UP files. Writes test/RESULT.txt with passed or failed only.
No number from these files is to be written anywhere else.
Run: python3 -I test/run_test.py
"""
import os, subprocess, sys
import numpy as np
import pandas as pd

T = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(T)
D = os.path.join(T, "madeup")
os.makedirs(D, exist_ok=True)
rng = np.random.default_rng(20261218)
HEAD = "MADE UP, FOR EXECUTION ONLY\n"
MODELS = ["GLM", "InternLM", "GPT-4"]

# made-up hierarchy: large 1 (to be excluded) and large 2 and 6; 2 medium each, uneven small and fine counts
rows = []
for lg, meds in (("1", ["1-01"]), ("2", ["2-01", "2-02"]), ("6", ["6-01", "6-02"])):
    for m in meds:
        for s_i in range(1, 3 + (m.endswith("2"))):
            small = f"{m}-{s_i:02d}"
            for f_i in range(1, 2 + 3 * s_i):
                rows.append([f"{small}-{f_i:02d}", small, m, lg, "made-up title", "", ""])
hier = pd.DataFrame(rows, columns=["fine", "small", "medium", "large", "fine_title", "small_title", "medium_title"])
with open(os.path.join(D, "hierarchy.tsv"), "w") as f:
    f.write(HEAD); hier.to_csv(f, sep="\t", index=False)
with open(os.path.join(D, "descriptions.tsv"), "w") as f:
    f.write(HEAD); f.write("fine\ttitle\ttitle_found_at_start\tmarker\tdescription\n")
    for c in hier["fine"]:
        f.write(f"{c}\tmade-up title\tTrue\t\tmade-up description\n")

# made-up labels, 8 runs: planted share of E1 by large category and model; three fixed occupations
p_e1 = {("2", "GLM"): 0.7, ("2", "InternLM"): 0.3, ("2", "GPT-4"): 0.5, ("6", "GLM"): 0.2, ("6", "InternLM"): 0.1, ("6", "GPT-4"): 0.1, ("1", "GLM"): 0.9, ("1", "InternLM"): 0.9, ("1", "GPT-4"): 0.9}
K = list(hier.loc[hier["large"] != "1", "fine"])
fixed = {K[5]: ["E1"] * 8, K[6]: ["E0"] * 8, K[7]: ["E2"] * 4 + ["E3"] * 4,
         K[8]: ["E1"] * 4 + ["E0"] * 4, K[9]: ["E1"] * 5 + ["E0"] * 3}
lab = []
for c, lg in zip(hier["fine"], hier["large"]):
    for m in MODELS:
        ls = fixed.get(c) or list(rng.choice(["E1", "E0"], size=8, p=[p_e1[(lg, m)], 1 - p_e1[(lg, m)]]))
        for r, l in enumerate(ls, 1):
            lab.append([c, m, r, f"Answer: {l}"])
with open(os.path.join(D, "stub_labels.tsv"), "w") as f:
    f.write(HEAD); pd.DataFrame(lab, columns=["fine", "model", "run", "label"]).to_csv(f, sep="\t", index=False)
ex = [[m, e, float(rng.choice([0.2, 0.4, 0.6]))] for m in sorted(set(hier["medium"])) for e in range(3)]
with open(os.path.join(D, "expert.tsv"), "w") as f:
    f.write(HEAD); pd.DataFrame(ex, columns=["medium", "expert", "score"]).to_csv(f, sep="\t", index=False)

res = []
def check(name, ok):
    res.append(f"{name}: {'passed' if ok else 'failed'}")

def run(args):
    r = subprocess.run([sys.executable, "-I"] + args, capture_output=True, text=True)
    return r.returncode == 0, r

O = os.path.join(D, "out"); os.makedirs(O, exist_ok=True)
ok, r = run([os.path.join(ROOT, "code", "02_label.py"), "--descriptions", os.path.join(D, "descriptions.tsv"),
             "--backend", "stub", "--stub-file", os.path.join(D, "stub_labels.tsv"), "--out", os.path.join(O, "labels.tsv")])
check("02_label.py runs with the stub", ok)
lab_out = pd.read_csv(os.path.join(O, "labels.tsv"), sep="\t", dtype=str, keep_default_na=False)
n_kept = (hier["large"] != "1").sum()
check("02 writes one label per kept occupation, model and run, large category 1 left out", len(lab_out) == n_kept * 3 * 8)
check("02 reads every label from the answers", (lab_out["label"].str.match(r"E[0-3]$")).all())
ok_paid, r2 = run([os.path.join(ROOT, "code", "02_label.py"), "--backend", "openai", "--descriptions", os.path.join(D, "descriptions.tsv"), "--out", os.path.join(O, "x.tsv")])
check("02 refuses the paid backend without --allow-paid-calls", (not ok_paid) and "refused" in (r2.stderr + r2.stdout))

for agg in ("direct", "chained"):
    od = os.path.join(O, agg)
    ok, r = run([os.path.join(ROOT, "code", "03_scores.py"), "--labels", os.path.join(O, "labels.tsv"), "--hierarchy",
                 os.path.join(D, "hierarchy.tsv"), "--expert", os.path.join(D, "expert.tsv"), "--agg", agg, "--outdir", od])
    check(f"03_scores.py runs ({agg})", ok)
od = os.path.join(O, "direct")
fine = pd.read_csv(os.path.join(od, "scores_fine.tsv"), sep="\t", index_col=0)
c5, c6, c7, c8, c9 = [K[i] for i in range(5, 10)]
check("points: all E1 gives 1, all E0 gives 0, E2 and E3 give 0.5", all(abs(fine.loc[c5, m] - 1) < 1e-12 and abs(fine.loc[c6, m]) < 1e-12 and abs(fine.loc[c7, m] - 0.5) < 1e-12 for m in MODELS))
check("combined is the mean of the three models", np.allclose(fine["combined"], fine[MODELS].mean(axis=1)))
check("large category 1 is excluded from the scores", not any(str(i).startswith("1-") for i in fine.index))
# independent recomputation of the medium means, both readings
lab_out["pts"] = lab_out["label"].map({"E0": 0, "E1": 1, "E2": 0.5, "E3": 0.5})
f2 = lab_out.groupby(["fine", "model"])["pts"].mean().unstack()
h2 = hier.set_index("fine")
direct = {m: f2[MODELS].groupby(lambda c: h2.loc[c, "medium"]).mean() for m in [0]}[0]
med_d = pd.read_csv(os.path.join(od, "scores_medium.tsv"), sep="\t", index_col=0)
check("direct medium means equal an independent computation", np.allclose(med_d.loc[direct.index, MODELS].values, direct.values))
sm = f2[MODELS].groupby(lambda c: h2.loc[c, "small"]).mean()
chained = sm.groupby(lambda c: c[:4]).mean()
med_c = pd.read_csv(os.path.join(O, "chained", "scores_medium.tsv"), sep="\t", index_col=0)
check("chained medium means equal an independent computation", np.allclose(med_c.loc[chained.index, MODELS].values, chained.values))
check("the two readings differ when categories are uneven (the switch matters)", not np.allclose(med_c.loc[chained.index, MODELS].values, med_d.loc[chained.index, MODELS].values))
cons = pd.read_csv(os.path.join(od, "consistency.tsv"), sep="\t").set_index("model")["share_more_than_half_consistent"]
cf = pd.read_csv(os.path.join(od, "consistency_fine.tsv"), sep="\t")
cf = cf.set_index(["model", "fine"])["consistent"]
check("consistency: the 4 to 4 occupation is not consistent and the 5 to 3 one is, for every model", all((not cf[(m, c8)]) and cf[(m, c9)] for m in MODELS))
check("consistency share per model equals the mean of the per-occupation flags", all(abs(cons[m] - cf[m].mean()) < 1e-12 for m in MODELS))
exp_med = pd.DataFrame(ex, columns=["medium", "expert", "score"]).groupby("medium")["score"].mean(); exp_med = exp_med[~exp_med.index.str.startswith("1-")]
check("expert medium score is the mean over experts", np.allclose(med_d.loc[exp_med.index, "expert"], exp_med))
# planted effect: share of E1 by large category and model, inside a 95 percent binomial interval
lg_d = pd.read_csv(os.path.join(od, "scores_large.tsv"), sep="\t", index_col=0)
lg_d.index = lg_d.index.astype(str)
inside = True
for (lg, m), p in p_e1.items():
    if lg == "1":
        continue
    sub = lab_out[(lab_out["model"] == m) & (lab_out["fine"].str[0] == lg) & ~lab_out["fine"].isin(fixed)]
    n = len(sub); est = (sub["label"] == "E1").mean()
    inside &= abs(est - p) < 1.96 * np.sqrt(p * (1 - p) / n)
check("planted E1 shares come back inside their 95 percent intervals (stub labels)", bool(inside))
lg_ind = f2[MODELS].groupby(lambda c: c[0]).mean()
check("03 large-category scores (direct) equal an independent mean of fine scores", np.allclose(lg_d.loc[lg_ind.index, MODELS].values, lg_ind.values))
inside03 = True
for (lg, m), p in p_e1.items():
    if lg == "1":
        continue
    nonfixed = [c for c in fine.index if c[0] == lg and c not in fixed]
    est = fine.loc[nonfixed, m].mean()
    inside03 &= abs(est - p) < 1.96 * np.sqrt(p * (1 - p) / (8 * len(nonfixed)))
check("planted E1 shares come back from 03's fine scores inside their 95 percent intervals", bool(inside03))
ok, r = run([os.path.join(ROOT, "code", "04_tables.py"), "--outdir", od])
check("04_tables.py runs and writes Table 1 and Table 2", ok and os.path.exists(os.path.join(od, "table1.txt")))
import importlib.util
spec = importlib.util.spec_from_file_location("t", os.path.join(ROOT, "code", "04_tables.py")); Tm = importlib.util.module_from_spec(spec); spec.loader.exec_module(Tm)
check("stars: p 0.0147 gives one star, p 0.0001 three", Tm.stars(0.0147) == "*" and Tm.stars(0.0001) == "***" and Tm.stars(0.2) == "")

# one labels file per model (the openai backend's way of working): nothing lost, nothing written over, nothing dropped in silence
S02, S03 = os.path.join(ROOT, "code", "02_label.py"), os.path.join(ROOT, "code", "03_scores.py")
base = [S02, "--descriptions", os.path.join(D, "descriptions.tsv"), "--backend", "stub", "--stub-file", os.path.join(D, "stub_labels.tsv")]
parts = [os.path.join(O, f"labels_{m}.tsv") for m in MODELS]
for m, p in zip(MODELS, parts):
    run(base + ["--models", m, "--out", p])
os_ = os.path.join(O, "parts")
ok, r = run([S03, "--labels"] + parts + ["--hierarchy", os.path.join(D, "hierarchy.tsv"), "--outdir", os_])
same = ok and pd.read_csv(os.path.join(os_, "scores_fine.tsv"), sep="\t", index_col=0).equals(fine)
check("03 reads one labels file per model and gives the scores of the single file", same)
check("03 reports no dropped occupation when none is dropped", ok and "warning" not in r.stdout)
before = open(parts[0]).read()
ok, r = run(base + ["--models", "GPT-4", "--out", parts[0]])
check("02 refuses to write over an existing labels file", (not ok) and open(parts[0]).read() == before)
ok, r = run([S03, "--labels", parts[0], parts[0], "--hierarchy", os.path.join(D, "hierarchy.tsv"), "--outdir", os_])
check("03 stops on the same labels given twice", (not ok) and "repeat" in r.stderr)
gap = pd.read_csv(os.path.join(O, "labels.tsv"), sep="\t", dtype=str, keep_default_na=False)
gap.loc[(gap["fine"] == c5) & (gap["model"] == "GLM"), "label"] = ""        # no readable GLM label
gap = gap[gap["fine"] != c6]                                                   # never labelled
gap.loc[gap["fine"] == c7, "fine"] = "2-77-01-01"                              # a code the hierarchy lacks
gap.to_csv(os.path.join(O, "gap.tsv"), sep="\t", index=False)
ok, r = run([S03, "--labels", os.path.join(O, "gap.tsv"), "--hierarchy", os.path.join(D, "hierarchy.tsv"), "--outdir", os_])
g = pd.read_csv(os.path.join(os_, "scores_fine.tsv"), sep="\t", index_col=0)
check("03 leaves the combined score blank when one model has no label", ok and np.isnan(g.loc[c5, "combined"]) and g["combined"].isna().sum() == 1)
check("03 reports occupations missing from either file", "1 labelled occupations are not in the hierarchy" in r.stdout and "2 occupations of the hierarchy have no readable label" in r.stdout)
check("no script holds a path of one computer", not any("/Us" + "ers/" in open(os.path.join(ROOT, "code", f), encoding="utf-8").read() for f in os.listdir(os.path.join(ROOT, "code")) if f.endswith(".py")))

import shutil
shutil.rmtree(O)  # outputs computed from made-up files are not kept
open(os.path.join(T, "RESULT.txt"), "w").write("Execution test on made-up files (MADE UP, FOR EXECUTION ONLY), " + "2026-12-21\n" + "\n".join(res) + "\n")
print("\n".join(res))
