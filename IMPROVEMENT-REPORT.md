# Improvement report: Large Language Models at Work in China's Labor Market

| | |
|---|---|
| Study | Large Language Models at Work in China's Labor Market |
| Authors | Qin Chen, Jinfeng Ge, Huaqing Xie, Xingcheng Xu and Yanqing Yang, 2025 |
| Version used | arXiv 2308.08776, version 2 (4 May 2025), https://arxiv.org/abs/2308.08776v2; published in China Economic Review 92 (2025), 102413. Pages below are pages of the arXiv PDF |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code written by the census project, not run to the main output; mark "our code" |
| Date | 18 December 2026 (searches, code, checks); 21 December 2026 (second check, corrections, this report) |
| Done by | Claude Opus 5.5 (searches, plan, code and checks) and Claude Opus 5.6 (second check, corrections, report), under the census project's improvement protocol |
| Cost | 10.01 dollars at API list prices: 8.14 for the plan, code and checks of 18 December and 1.87 for the second check |

## 1. Summary
The paper asks three language models how exposed each of 1,606 Chinese occupations is to language models, and finds mean
scores of 0.44 (GLM), 0.18 (InternLM) and 0.24 (GPT-4) (Table 1). The authors published no code and no data. This work
adds code for the whole chain, from the public occupational dictionary to Tables 1 and 2, which moves the study from
3 to 4 of 7. The models were not asked to label anything, so the main output is not reproduced.

## 2. What the authors published
The paper, a posted appendix and the arXiv source (text, tables and figure images). The journal version says "Data will be
made available on request." The prompt, the model versions and the temperature are not printed. Places searched on
18 December 2026, unless another date is given:

- GitHub: searches on the title, the topic, the arXiv number and the DOI, and all repositories of one co-author. Nothing
  for this paper. No account was found for the other four authors.
- OSF, Harvard Dataverse and Zenodo: nothing for this paper.
- openICPSR: not searched. The site answered with an error.
- Journal page: refused the script. The journal PDF was read from a co-author's homepage, which lists no data or code.
- arXiv source of version 2: no data, no code, no prompt.
- arXiv version 1 (read on 21 December 2026): no prompt, model version or temperature value either.

## 3. What was improved
- `code/01_ocd.py` reads the 2022 Occupational Classification Dictionary from two public PDFs. It writes the hierarchy of
  categories and the description of each occupation.
- `code/02_label.py` sends each title and description to a language model, eight times per model. It refuses to make calls
  without a switch that allows paid calls. `code/prompt_zh.txt` is the prompt, in our own Chinese wording of the paper's
  rubric (Appendix B.1, PDF p. 35). It is a placeholder here, because the rubric is the authors' text: it says what to paste, and the script stops with a
  message while it is not filled. `code/prompt_en.txt` is a placeholder for the English rubric as printed, a reference only. No test needs either file.
- `code/03_scores.py` turns labels into points, averages the runs and the models, and averages up the hierarchy. It also
  computes the consistency shares of Table 5.
- `code/04_tables.py` writes Table 1, Table 2 and the correlation of Figure 1.
- `code/05_check_printed.py` runs the checks that need no labels (section 4).

## 4. How it was checked
Run by the census project's agents on 18 December and again on 21 December 2026. The second run gave identical output
before the corrections listed below.

- **Counts of the dictionary: passed.** The consultation draft gives 8, 79, 449 and 1,636 categories, and 1,606
  occupations after three large categories are left out. All equal the paper (Sections 3.1 and 4.1). The 63 categories of
  Table 2 are the same set as ours. The paper does not explain the drop from 79 to 63: 11 are in the excluded large
  categories, and five "other" categories hold no occupation.
- **Tables from the printed Table 2: passed.** This takes the authors' printed scores as input. It is not a reproduction.

| Quantity | Ours | Printed |
|---|---|---|
| Table 1, medium categories, mean: GLM, InternLM, GPT-4 | 0.3997, 0.1432, 0.2164 | 0.40, 0.14, 0.22 |
| Table 1, medium categories, standard deviation | 0.1502, 0.0981, 0.1752 | 0.15, 0.10, 0.18 |
| Table 1, correlation GLM with InternLM | 0.5938*** | 0.5938*** |
| Table 1, correlation GLM with GPT-4 | 0.3060* | 0.306* |
| Table 1, correlation InternLM with GPT-4 | 0.4807*** | 0.4807*** |
| Table 1, occupations, mean, from weighted medium scores | 0.4355, 0.1777, 0.2382 | 0.44, 0.18, 0.24 |
| Figure 1, experts with models | 0.6531 | 0.65 |

- **Averaging rule: passed.** The five bars of Figure 10, read from the image, equal the printed medium scores weighted by
  their numbers of occupations, within 0.0003. Unweighted means miss by up to 0.015.
- **Whole sixteenths (added 21 December 2026): passed for GPT-4, in part for the other two.** Eight labels worth 0, 0.5 or
  1 make every occupation score a multiple of one sixteenth. All 63 printed GPT-4 scores fit that rule with the draft's
  numbers of occupations. Only 55 fit with the final edition's numbers, and about 3 would fit by chance. This supports the
  edition, the eight runs and the plain mean. For InternLM 48 fit and for GLM 21. A likely reason, not confirmed, is that
  some of their occupations have fewer than eight usable labels.
- **Execution test on made-up files: passed, 27 of 27 items.** No number from those files is kept.
- **Not testable from the paper:** the standard deviations and correlations of the 1,606 occupation scores (Table 1), the
  consistency shares (Table 5) and the scores of small categories.

The second check found and corrected four faults in the code. None changes a number above.

- The labelling step ran once per model and wrote each model over the last one, and the scoring step read one file. The
  labels of two models would have been lost. Each model now has its own file, and no file is written over by default.
- Occupations found in only one of the two inputs were dropped without a message. They are now counted in a warning.
- The combined score was a mean of two models when the third had no readable label. It is now blank, with a warning.
- The check script read a file on the project's own computer. It now reads Table 2 from the arXiv source.

Seven of the 27 test items cover these faults. All seven fail on the earlier code.

## 5. What it does not do
- It does not reproduce the exposure scores. No model labelled any occupation, and none was labelled by hand.
- A later run of the labelling may not match the paper. The prompt, versions and temperature are unknown.
- It does not cover the paper's results on wages, experience, vacancies, industries or demographic groups, or its theory.
- The study is about China. It gives no US estimate.

## 6. Choices the paper does not state
All are in `out/choices.tsv`, with the page and the reason. The ones that matter most:

- Edition of the dictionary: the public consultation draft of July 2022. It is the only public file found with
  descriptions, and its counts equal the paper's. The final edition's table gives 450 small categories and 1,639
  occupations.
- Prompt: our Chinese wording (not included, see section 3). The paper's rubric prints "a 50 reduction", read here as 50 percent.
- Averaging: each level is a plain mean of its occupations. Switch: `--agg chained`.
- Model versions: left open. Table 5 and Figure 16 name GLM2.
- Temperature: 1.0 by default. The paper gives no value. Switch: `--temperature`.
- Unreadable answers: left out of the mean, with a warning.

Two slips in the paper, for readers who compare. Section 4.1 sends the reader to Figure 16 for the expert comparison, which
is Figure 1. The two axis labels of Figure 16 appear swapped: by Table 2, the horizontal axis holds the plain mean, and the
vertical axis holds the weighted score divided by three (four points checked).

## 7. How to get the data
- Dictionary: published by the Chinese government. The official sites refused the script. A third party's copy is at
  github.com/docrealm/catalog-occupational-classification (commit a02123ad). It has no licence, so no file or text of it
  is included. Addresses and checksums are in `improved/inputs/SOURCES.tsv`.
- Table 2 and the figure images: in the arXiv source, https://arxiv.org/e-print/2308.08776v2.
- The prompt: the rubric of Appendix B.1 of the paper (PDF p. 35). Our translation goes in `code/prompt_zh.txt`.
- Model labels: they do not exist publicly. New ones need paid GPT-4 calls, and GLM and InternLM through a service or their
  open weights. That is 38,544 labels in all (1,606 occupations, 3 models, 8 runs).
- Expert scores by expert, and the job postings: held by the authors and their data provider. Not obtained.

## 8. How to run it
Python 3 with pandas, numpy, scipy, PyMuPDF and Pillow. Run with Python 3.11.11, pandas 2.2.3, numpy 1.26.4, scipy 1.13.1,
PyMuPDF 1.27.2 and Pillow 11.0.0. From the folder `improved/`. Put the files of `inputs/SOURCES.tsv` in `inputs/`, and unpack the arXiv source into
`inputs/arxiv-src/x/`.

```
python3 -I code/01_ocd.py
python3 -I code/05_check_printed.py
python3 -I test/run_test.py
```

The test writes its made-up files itself and needs none of the inputs.

With labels, one file per model:

```
python3 -I code/03_scores.py --labels out/labels_GLM.tsv out/labels_InternLM.tsv out/labels_GPT-4.tsv
python3 -I code/04_tables.py
```

## 9. Files
- `README.md` (top): what this is, where to get the original materials, running.
- `improved/`: `README.md`; `code/`, five scripts and two placeholders for the prompt (the authors' rubric in English and our Chinese
  translation of it); `out/`, the checks, counts and choices; `test/`, the execution test and its result; `inputs/SOURCES.tsv`, the
  addresses. The input files are not included.
