"""05_check_printed.py: the checks that can run without model labels.

1. OCD counts from 01_ocd.py against the paper (PDF pp. 6 and 10; Table 2 has 63 rows).
2. The statistics code of 04_tables.py run on the printed Table 2 (inputs taken as printed): Table 1 medium panel
   and the Figure 1 correlation; the combined column against the mean of the three model columns.
3. Large-category means of the printed Table 2 (chained reading: mean of medium categories) against the bars of
   Figure 10 (LLMs) and Figure 11 (experts), read by pixel from the PNG files of the arXiv source.
4. If a medium score is the plain mean of its n fine occupations, each scored by 8 labels worth 0, 0.5 or 1, it is a whole
   number of sixteenths divided by n. Tested on every printed model score, with the n of each edition of the dictionary.
The printed Table 2 is read from its LaTeX file in the arXiv source (inputs/SOURCES.tsv has the address).
Writes out/checks.txt and out/table2_printed.tsv.
"""
import importlib.util, os, re
import numpy as np
import pandas as pd
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TABLE2 = os.path.join(ROOT, "inputs", "arxiv-src", "x", "table_tex", "table_medium_occupation_score.tex")
IMG = os.path.join(ROOT, "inputs", "arxiv-src", "x", "img_exposure")
spec = importlib.util.spec_from_file_location("t", os.path.join(HERE, "04_tables.py"))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
spec = importlib.util.spec_from_file_location("o", os.path.join(HERE, "01_ocd.py"))
O = importlib.util.module_from_spec(spec); spec.loader.exec_module(O)


def printed_table2():
    """Rows "code & title & Expert & GLM & GPT4 & InternLM & combined" (column order from the table's header)."""
    rows = []
    for ln in open(TABLE2, encoding="utf-8"):
        cells = [c.strip().rstrip("\\").strip() for c in ln.split("&")]
        if len(cells) == 7 and re.fullmatch(r"[2-6]-\d\d", cells[0]):
            rows.append(cells[:2] + [float(c) for c in cells[2:]])
    return pd.DataFrame(rows, columns=["medium", "title", "expert", "GLM", "GPT-4", "InternLM", "combined"]).set_index("medium")


def in_sixteenths(score, n):
    """True when some whole k gives k / (16 n) equal to the score at the four printed digits."""
    return abs(round(score * 16 * n) / (16 * n) - score) <= 0.000051


def read_bars(png):
    a = np.asarray(Image.open(png).convert("RGB")).astype(int)
    h, w, _ = a.shape
    dark = (a.sum(axis=2) < 150)
    blue = (abs(a[:, :, 0] - 53) < 25) & (abs(a[:, :, 1] - 132) < 25) & (abs(a[:, :, 2] - 189) < 25)
    axis_x = int(np.argmax(dark.sum(axis=0)[: w // 4]))           # y axis line
    base_y = int(np.argmax(dark.sum(axis=1)))                     # x axis line
    col = axis_x - 8                                              # tick marks left of the y axis
    rows = np.where(dark[:, col - 3: col + 1].any(axis=1))[0]
    groups = np.split(rows, np.where(np.diff(rows) > 1)[0] + 1)
    ticks = sorted(float(g.mean()) for g in groups if len(g) > 0)  # top to bottom
    vals = [0.05 * k for k in range(len(ticks) - 1, -1, -1)]      # 0.40 ... 0.00 when 9 ticks
    slope, icpt = np.polyfit(ticks, vals, 1)
    row = blue[base_y - 5]
    xs = np.where(row)[0]
    runs = np.split(xs, np.where(np.diff(xs) > 1)[0] + 1)
    bars = []
    starts = [r[0] for r in runs if len(r) > 20]
    ends = [r[-1] for r in runs if len(r) > 20]
    # the white dashed grid line splits each bar in two runs: merge runs closer than 15 pixels
    merged = []
    for s, e in zip(starts, ends):
        if merged and s - merged[-1][1] < 15:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    for s, e in merged:
        c = s + (e - s) // 4                                      # off the centre grid line
        top = int(np.where(blue[:, c])[0].min())
        bars.append(round(slope * (top - 0.5) + icpt, 4))
    resid = max(abs(slope * t + icpt - v) for t, v in zip(ticks, vals))
    return bars, len(ticks), resid


def main():
    out = []
    t2 = printed_table2()
    t2.to_csv(os.path.join(ROOT, "out", "table2_printed.tsv"), sep="\t")
    out.append(f"Printed Table 2 (PDF pp. 41-44, read from the LaTeX source of arXiv v2): {len(t2)} rows, columns expert, GLM, GPT-4, InternLM, combined")

    # 1. OCD counts
    out.append("\n1. OCD 2022 counts (01_ocd.py, consultation draft; out/ocd_counts.txt has the final edition too)")
    c = open(os.path.join(ROOT, "out", "ocd_counts.txt")).read()
    m = re.search(r"draft: large (\d+), medium (\d+), small (\d+), fine (\d+)", c)
    k = re.search(r"draft: fine outside large categories 1, 7, 8: (\d+)", c)
    q = re.search(r"draft: medium categories of large 2 to 6 with at least one fine occupation: (\d+)", c)
    pairs = [("large categories", 8, int(m.group(1))), ("medium categories", 79, int(m.group(2))),
             ("small categories", 449, int(m.group(3))), ("fine categories", 1636, int(m.group(4))),
             ("fine categories outside large 1, 7, 8", 1606, int(k.group(1))),
             ("medium categories in Table 2 / with fine occupations in large 2 to 6", len(t2), int(q.group(1)))]
    for name, paper, ours in pairs:
        out.append(f"   {name}: paper {paper}, ours {ours}: {'equal' if paper == ours else 'DIFFERENT'}")
    hier = pd.read_csv(os.path.join(ROOT, "out", "ocd_hierarchy_draft.tsv"), sep="\t", dtype=str)
    ocd_med = set(hier.loc[hier["large"].isin(list("23456")), "medium"])
    same = ocd_med == set(t2.index)
    out.append(f"   the 63 codes of Table 2 against the OCD medium codes with fine occupations in large 2 to 6: {'same set' if same else 'DIFFERENT'}")
    fm = re.search(r"final: large (\d+), medium (\d+), small (\d+), fine (\d+)", c)
    out.append(f"   final edition's classification table, for comparison: large {fm.group(1)}, medium {fm.group(2)}, small {fm.group(3)}, fine {fm.group(4)} (parsed; differs from the paper)")

    # 2. statistics on printed Table 2
    models = ["GLM", "InternLM", "GPT-4"]
    s = T.summary(t2, models)
    out.append("\n2. Table 1 medium panel from the printed Table 2 (inputs taken as printed; 04_tables.py functions)")
    printed_mean = {"GLM": 0.40, "InternLM": 0.14, "GPT-4": 0.22}
    printed_std = {"GLM": 0.15, "InternLM": 0.10, "GPT-4": 0.18}
    for mo in models:
        for stat, pr in (("mean", printed_mean), ("std", printed_std)):
            v = s.loc[stat, mo]
            out.append(f"   {mo} {stat}: paper {pr[mo]:.2f}, ours {v:.4f}: {'equal at 2 digits' if round(v, 2) == pr[mo] else 'DIFFERENT'}")
    out.append(f"   count: paper 63, ours {int(s.loc['count', 'GLM'])}")
    ct = T.corr_table(t2, models)
    printed_corr = {("GLM", "InternLM"): "0.5938***", ("GLM", "GPT-4"): "0.306*", ("InternLM", "GPT-4"): "0.4807***"}
    for (x, y), pr in printed_corr.items():
        ours = ct.loc[x, y]
        r_p, st_p = re.match(r"([\d.]+)(\**)", pr).groups(); r_o, st_o = re.match(r"([\d.]+)(\**)", ours).groups()
        ok = round(float(r_o), len(r_p.split(".")[1])) == float(r_p) and st_o == st_p
        out.append(f"   corr {x} with {y}: paper {pr}, ours {ours}: {'equal (digits and stars)' if ok else 'DIFFERENT'}")
    f1 = T.figure1_corr(t2)
    out.append(f"   Figure 1 correlation expert with combined: paper 0.65, ours {f1:.4f}: {'equal at 2 digits' if round(f1, 2) == 0.65 else 'DIFFERENT'}")
    # the fine-category means of Table 1 from the printed medium scores weighted by the draft's fine counts
    hh = pd.read_csv(os.path.join(ROOT, "out", "ocd_hierarchy_draft.tsv"), sep="\t", dtype=str)
    nfm = hh[hh["large"].isin(list("23456"))].groupby("medium")["fine"].nunique()
    printed_fine = {"GLM": 0.44, "InternLM": 0.18, "GPT-4": 0.24}
    out.append(f"   Table 1 fine panel (mean over {int(nfm.sum())} fine occupations) from the printed medium scores weighted by fine counts:")
    for mo in models:
        v = float((t2[mo] * nfm).sum() / nfm.sum())
        out.append(f"   {mo} fine mean: paper {printed_fine[mo]:.2f}, ours {v:.4f}: {'equal at 2 digits' if round(v, 2) == printed_fine[mo] else 'DIFFERENT'}")
    d = (t2["combined"] - t2[models].mean(axis=1)).abs().max()
    out.append(f"   combined column against the mean of the three model columns: largest gap {d:.5f} (rounding of printed values: under 0.0001 means equal)")

    # 3. large categories against Figures 10 and 11
    out.append("\n3. Large categories: mean of the printed medium scores (chained reading) against the bars read by pixel")
    order = ["2", "3", "4", "6", "5"]  # left to right, read from the bar labels of both figures
    names = {"2": "Professionals and Technicians", "3": "Clerks and Related Workers", "4": "Social Production Services and Living Services Workers",
             "6": "Manufacturing and Related Workers", "5": "Agricultural, Forestry, Husbandry, Fishery Production and Support Workers"}
    t2["large"] = [c[0] for c in t2.index]
    for col, png, fig in (("combined", "fig_large_score_GLM2+Internlm+GPT.png", "Figure 10 (LLMs)"),
                          ("expert", "fig_large_score_expert.png", "Figure 11 (experts)")):
        bars, nt, resid = read_bars(os.path.join(IMG, png))
        ours = t2.groupby("large")[col].mean()
        # the same means weighted by the number of fine occupations (direct reading: each level a mean of fine
        # scores, if the medium scores are too) and by the number of small categories (mean of small scores)
        nf = hier[hier["large"].isin(list("23456"))].groupby("medium")["fine"].nunique()
        ns = hier[hier["large"].isin(list("23456"))].groupby("medium")["small"].nunique()
        wf = (t2[col] * nf).groupby(t2["large"]).sum() / nf.groupby(t2["large"]).sum()
        ws = (t2[col] * ns).groupby(t2["large"]).sum() / ns.groupby(t2["large"]).sum()
        out.append(f"   {fig}: {nt} ticks, largest tick misfit {resid:.5f}; bars left to right; gaps are ours minus bar")
        for lg, b in zip(order, bars):
            out.append(f"      {names[lg]} (large {lg}): bar {b:.4f}; mean of medium {ours[lg]:.4f} (gap {ours[lg] - b:+.4f}); "
                       f"weighted by fine occupations {wf[lg]:.4f} (gap {wf[lg] - b:+.4f}); weighted by small categories {ws[lg]:.4f} (gap {ws[lg] - b:+.4f})")
    # 4. whole sixteenths
    out.append("\n4. Printed medium scores that are a whole number of sixteenths over n (n = fine occupations of the category)")
    editions = {"draft": {c for c in hier["fine"]}, "final": O.counts(O.text_of(O.FINAL))[0]}
    ns = {e: pd.Series([c[:4] for c in codes if c[0] in "23456"]).value_counts() for e, codes in editions.items()}
    for e, n in ns.items():
        by_chance = sum(min(1, 16 * n[k] * 0.0001) for k in t2.index)
        hits = ", ".join(f"{mo} {sum(in_sixteenths(t2.loc[k, mo], n[k]) for k in t2.index)}" for mo in models)
        out.append(f"   {e} edition's n: {hits}, of {len(t2)} (by chance about {by_chance:.1f})")
    differ = [k for k in t2.index if ns["draft"][k] != ns["final"][k]]
    missed = [k for k in t2.index if not in_sixteenths(t2.loc[k, "GPT-4"], ns["final"][k])]
    out.append(f"   n differs between the editions in {len(differ)} categories: {', '.join(differ)}")
    out.append(f"   GPT-4 scores that miss with the final edition's n: {', '.join(missed)}")
    open(os.path.join(ROOT, "out", "checks.txt"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
