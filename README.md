# ilostat-occupational-injury-sex-ratios

Analysis code and derived results for an observational ecological analysis of ILOSTAT country-year data comparing male-to-female occupational injury rate ratios for fatal versus non-fatal injuries across 50 countries (1990–2025).

## Study summary

- Data: public ILOSTAT aggregate country-year indicators (International Labour Organization, https://ilostat.ilo.org / https://rplumber.ilo.org/data/indicator/), downloaded 18 December 2026.
  - `INJ_FATL_SEX_MIG_RT_A`, `INJ_NFTL_SEX_MIG_RT_A` — fatal and non-fatal occupational injury rates per 100,000 workers by sex and migrant status.
  - `INJ_FATL_SEX_MIG_NB_A`, `INJ_NFTL_SEX_MIG_NB_A` — case counts.
  - `INJ_WORK_SEX_MIG_NB_A` — workers in the reference group (thousands).
- Sample: country-years with both male and female published rates for both outcomes (Migrant status: Total); base joint panel 692 country-years / 70 countries, analytic panel 685 / 69 after anomaly exclusions, primary double-Reported paired sample 503 / 50.
- Measures: fatal and non-fatal male-to-female rate ratios; ratio of ratios (RoR = fatal sex ratio / non-fatal sex ratio); country-clustered CR1 standard errors; country fixed-effects models.
- Software: Python 3.14 (NumPy, pandas, SciPy, statsmodels); see `docs/Codebook_and_algorithms.md`.

## Repository contents

- `code/download_ilostat.py` — ILOSTAT R API download of the five indicator files.
- `code/build_stage2.py` — panel construction, rate–count reconciliation, anomaly screening, coverage/denominator coding, descriptive tables.
- `code/model.py` — paired contrasts, country fixed-effects models (Model A/B), heterogeneity summaries.
- `code/robustness_supplement.py` — identical-denominator/reference-group subsets, leave-one-country-out, bootstrap checks.
- `code/make_figures.py` — Figures 1–4.
- `code/verify_reproducibility.py`, `code/build_manifest.py` — reproduction checks and file manifest.
- `results/` — derived country-year datasets (`analysis_dataset.csv`, `analysis_main_panel.csv`), model outputs (JSON/Markdown), descriptive tables, stage-2 data-preparation and robustness reports.
- `figures/` — Figures 1–4 (600 dpi PNG and TIFF) with captions and source map.
- `docs/` — data-preparation/coding report, analysis plan, codebook and algorithms, STROBE/RECORD mapping, verification log.
- `manuscript/Manuscript_draft_v0.6.md` — manuscript draft (Industrial Health submission format).

## Reproducing the analysis

1. Run `python code/download_ilostat.py` to fetch the five ILOSTAT indicator files (public API).
2. Run `python code/build_stage2.py`, then `python code/model.py`, `python code/robustness_supplement.py`, `python code/make_figures.py`.
3. Run `python code/verify_reproducibility.py` to check derived counts and model values against the reported outputs.

Scripts retain the local paths of the authors' working environment; adjust input/output paths before rerunning elsewhere.

## Data availability

The ILOSTAT indicator files are publicly available from the ILO (https://rplumber.ilo.org/data/indicator/; indicator IDs listed above). This repository contains derived aggregate country-year datasets, analysis code and results only; it does not redistribute any individual-level data.

## Contact

Chengxuan Wang, School of Safety Engineering, China University of Mining and Technology, Xuzhou 221116, Jiangsu, China. E-mail: 16263597@cumt.edu.cn. ORCID: 0009-0002-9609-2968.
