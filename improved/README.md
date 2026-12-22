# Large Language Models at Work in China's Labor Market (Chen, Ge, Xie, Xu and Yang): code written from the paper

Chen, Ge, Xie, Xu and Yang, arXiv 2308.08776 v2 (2025), China Economic Review 92 (2025) 102413. The authors published
no code and no data ("Data will be made available on request", journal version). This folder holds code written
from the paper for the chain of its main output: the exposure of Chinese occupations to language models, scored
by GLM, InternLM and GPT-4 from the descriptions of the Occupational Classification Dictionary 2022 (OCD), and
averaged into the category scores of Tables 1 and 2, the expert comparison of Figure 1 and Table 5.

The labelling by the three models is NOT run here: it needs paid model calls (GPT-4) or local runs of open-weight
models, and the ruling of the project lead. Everything before and after it is code that runs. The report is
[../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

## Scripts (run from this folder, Python 3 with pandas, numpy, scipy, PyMuPDF and Pillow)

| script | what it does | output |
|---|---|---|
| code/01_ocd.py | parses the two OCD 2022 PDFs: hierarchy (large, medium, small, fine) and the description of each fine occupation; counts per level for both editions | out/ocd_hierarchy_draft.tsv, out/ocd_descriptions.tsv, out/ocd_counts.txt |
| code/02_label.py | sends each occupation's title and description with the rubric to a model, 8 runs per model; backend stub (a labels file) or any OpenAI-compatible endpoint, which refuses to run without --allow-paid-calls | out/labels.tsv, or out/labels_<model>.tsv with one model |
| code/03_scores.py | labels to points, mean of the runs, consistency share (Table 5), three-model mean, exclusions, means up the hierarchy, expert means | out/scores_fine.tsv, scores_small.tsv, scores_medium.tsv, scores_large.tsv, consistency.tsv, consistency_fine.tsv |
| code/04_tables.py | Table 1 (count, mean, std, correlations with stars), Table 2 layout, Figure 1 correlation | out/table1.txt, out/table2.tsv |
| code/05_check_printed.py | checks that need no labels: OCD counts, the statistics of 04 run on the printed Table 2, large-category bars of Figures 10 and 11 read by pixel, the sixteenths check | out/checks.txt, out/table2_printed.tsv |
| test/run_test.py | execution test on made-up files (header "MADE UP, FOR EXECUTION ONLY"); outputs are deleted after the test | test/RESULT.txt (passed or failed only) |

Order: `python3 -I code/01_ocd.py`, then `python3 -I code/05_check_printed.py`. With labels:
`python3 -I code/02_label.py --backend ...` (once per model, one file each), then `code/03_scores.py --labels FILE FILE FILE
[--expert ...]`, then `code/04_tables.py`.

## Switches (each choice and its reason in out/choices.tsv)

- 01: `--edition draft|final` (default draft: its counts equal the paper's).
- 02: `--prompt` (default code/prompt_zh.txt: our Chinese translation of the rubric of the paper's Appendix B.1, PDF p. 35. The file here is a
  placeholder, because the rubric is the authors' text. Paste the translation in; the script stops with a message while the note is in the file.
  `code/prompt_en.txt` is a placeholder for the English rubric as printed, a reference only), `--models`, `--model-name`,
  `--base-url`, `--key-env` (name of the environment variable holding the key; the code reads the variable, never a
  key in a file), `--runs 8`, `--temperature 1.0`,
  `--limit`, `--exclude-large 1,7,8`, `--allow-paid-calls`, `--out`, `--overwrite` (an existing labels file is kept
  unless this is given).
- 03: `--weights 0,1,0.5,0.5` (points for E0, E1, E2, E3), `--agg direct|chained` (default direct, settled by the
  Figure 10 check), `--exclude-large 1,7,8`, `--expert` (file with medium, expert, score).

## Input layout

- out/ocd_descriptions.tsv: fine, title, title_found_at_start, marker, description.
- labels (02 output or a stub file): fine, model, run, label (E0 to E3) [, answer].
- expert file: medium, expert, score (0 to 1 in steps of 0.2, Appendix B.2).
- hierarchy: fine, small, medium, large, titles.

## How to get every input

- OCD 2022 PDFs (`inputs/`, addresses and sha256 in `inputs/SOURCES.tsv`): a third party's copy on GitHub
  (docrealm/catalog-occupational-classification, commit a02123ad). The official sites (mohrss.gov.cn, osta.org.cn)
  refused the script. The copy has no licence: the PDFs and `out/ocd_descriptions.tsv` are not included here.
- Paper, arXiv source (Table 2 and figure images for the check; unpack into `inputs/arxiv-src/x/`), journal version and appendix: public.
  Not included here.
- The prompt: the rubric of Appendix B.1 of the paper (PDF p. 35); see `code/prompt_zh.txt` and `code/prompt_en.txt`.
- Model labels: made by model calls (not done). GPT-4 by paid API; GLM and InternLM have open weights (versions
  not printed; Table 5 and Figure 16 say GLM2).
- Expert scores per expert, and the job-posting data of the wage results: the authors', on request.

## What the checks show (out/checks.txt)

- The consultation draft gives the paper's counts exactly: 8, 79, 449, 1636 categories and 1606 fine occupations
  outside the three excluded large categories. Table 2's 63 medium codes are the medium categories of large 2 to 6
  that hold at least one fine occupation (the five "other" categories ending in -99 hold none).
- The statistics code run on the printed Table 2 gives the medium panel of Table 1 (means, standard deviations,
  correlations and their stars) and the 0.65 of Figure 1.
- The large-category bars of Figure 10 equal the printed medium scores weighted by their counts of fine
  occupations, and the same weighting gives the fine-category means of Table 1 (0.44, 0.18, 0.24) at two digits.
  So the model scores at the medium and large levels are means of fine occupations (the small level is not tested
  by any printed number). The expert bars of Figure 11 equal plain means of the medium expert scores.
- All 63 printed GPT-4 medium scores are a whole number of sixteenths over the draft's number of fine occupations (55 with
  the final edition's numbers, about 3 by chance). This supports the edition, the 8 runs and the plain mean. Only 21 GLM and
  48 InternLM scores pass. A likely reason, not confirmed: some of their occupations have fewer than 8 usable labels.
