# Improvement of "Large Language Models at Work in China's Labor Market" (Chen, Ge, Xie, Xu and Yang)

arXiv 2308.08776 v2 (4 May 2025); China Economic Review 92 (2025) 102413.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the whole chain from the public occupational dictionary to Tables 1 and 2 (exposure of 1,606 Chinese occupations
to language models), with checks against the printed numbers and a test on made-up files. The models were not asked to label anything, so
the main output is not reproduced. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2308.08776v2. The journal version and a posted appendix are at
  https://xingchengxu.github.io/Publications/LLM-Work-China-CER-2025.pdf and
  https://xingchengxu.github.io/Publications/LLM-Work-China-CER-Appendix-2025.pdf. The authors published no code and no data ("Data will be
  made available on request", journal version).
- **The prompt**: the rubric of Appendix B.1 of the paper (PDF p. 35). The code needs our Chinese translation of it in
  `improved/code/prompt_zh.txt`; the placeholder file says what to paste. Only the calls to a model need it.
- **arXiv source of v2** (Table 2 and the figure images, read by the checks): https://arxiv.org/e-print/2308.08776v2, unpacked into
  `improved/inputs/arxiv-src/x/`.
- **Occupational Classification Dictionary 2022**: published by the Chinese government (the official sites refused the script). The copy used is a
  third party's, at https://github.com/docrealm/catalog-occupational-classification (commit a02123ad), with no licence. Addresses and checksums are
  in `improved/inputs/SOURCES.tsv`.
- **Model labels**: do not exist publicly. New ones need paid GPT-4 calls, and GLM and InternLM through a service or their open weights.
- **Expert scores by expert, and the job postings**: held by the authors and their data provider. Not obtained.

## Running

Python 3 with pandas, numpy, scipy, PyMuPDF and Pillow, from `improved/`, with the inputs above in `improved/inputs/`:

    python3 -I code/01_ocd.py
    python3 -I code/05_check_printed.py
    python3 -I test/run_test.py      # made-up files, needs no input

With labels, one file per model:

    python3 -I code/03_scores.py --labels out/labels_GLM.tsv out/labels_InternLM.tsv out/labels_GPT-4.tsv
    python3 -I code/04_tables.py

`improved/README.md` describes each script and switch.
