# Verification log — 只读哈希与关键计数核验（task-36；task-40 同步更新）

- 最近运行：2026-12-18 10:56（Asia/Shanghai）｜环境：Windows，Python 3.14.7，pandas 3.1.1，numpy 2.5.3，Pillow 12.3.0。
- 运行命令（只读，不写任何文件）：`python -X utf8 论文流水线/阶段3-ILOSTAT/reproducibility/verify_reproducibility.py`。
- 被校验的 `Data_and_code_manifest.json`：72 个文件、31,148,942 bytes；文件 SHA-256 = `c2c16b37b05c805ec61dc9fbec593bbf309e3237643ba2b45109ef92c1c04d87`（2026-12-18 10:55 由 task-40 重建）。
- **最终结果：SUMMARY: 99 passed, 0 failed, 99 checks**（退出码 0）。上一版 task-36（2026-12-18 10:48）为 87 passed / 0 failed（51 files；manifest SHA-256 `f542385d…965585`）；task-40 新增 obs_status 核查、v0.4、review_copy_v04 与 12 项新校验后全部通过。
- 说明：更早首轮自检曾发现校验脚本对基础面板 `double_reported` 的预期国家数笔误（写 52，实测 54），已改为 (520, 54) 并在 Codebook 注明“基础 692 未排除 EX：520/54；与 analytic_panel 交集 main_double_reported=513/52”，后续运行无失败。

## 本次（task-40）新增核对

| 核对项 | 结果 |
|---|---|
| 清单 72 个文件存在性、字节、SHA-256 | 72/72 一致（含 canonical `Manuscript_draft_v0.4.md`、历史 v0.3、obs_status 三件、`Revision_notes_v0.4.md`、`review_copy_v04` 的 docx/pdf/typeset_report 及 build 非页面文件、本包 docs/scripts） |
| `obs_status敏感性结果.json → meta.raw_file_hashes` 5 个原始文件 + `analysis_dataset_sha256` | 与清单、counts_stage2、实际文件一致 |
| 原始文件非空 `obs_status.label` 行数（实测重读） | 共 15：INJ_FATL_SEX_MIG_NB_A 7（Unreliable）、INJ_NFTL_SEX_MIG_NB_A 3（Break in series）、INJ_FATL_SEX_MIG_RT_A 5（Unreliable）；INJ_WORK_SEX_MIG_NB_A 与 INJ_NFTL_SEX_MIG_RT_A 无此列；与 JSON file_inventory 一致 |
| 15 个标记行与 692 基础面板匹配 | 15 条 detail 的 `in_analysis_dataset_692`/`in_main_double_reported_513`/`in_paired_valid_503` 均 false；标记 (国家, 年) 键与 `analysis_dataset.csv` 交集 0；0 行进入 692 / 513 / 503 |
| 派生 `obs_status_fatal` / `obs_status_nonfatal` | 在 692 行均为空（NaN）；只反映入样率文件行（fatal 取自 RT Male 行，nonfatal RT 无该列，NB 的 obs_status 未并入），非“原始无标记” |
| 保守剔除敏感性 | 剔除集合为空；行数 692→692、main 513→513、配对 503/50 不变；H1 几何均值 RoR 5.520152211044125 前后一致、delta=0；A1/A2 系数与 SE 共 10 项 after−baseline 最大绝对差 1.621×10⁻¹⁴（≤2.3×10⁻¹⁴）；结论 `need_rerun_main_results=false` |
| canonical 稿件与同步 | `Manuscript_draft_v0.4.md` 已入清单（`manuscript_v04`），v0.3 保留为 `manuscript_v03`；`Revision_notes_v0.4.md`、`review_copy_v04` 交付物已入清单；稿件/原始数据/旧 review 目录未被本包改动 |

## 关键核对摘要（延续 task-36，全部仍 PASS）

| 核对项 | 结果 |
|---|---|
| `download_log.json` 3 条记录 vs raw 文件字节与 SHA-256 | 3/3 一致 |
| `counts_stage2.json → sources.files` 5 个指标文件 vs 实际 | 5/5 一致 |
| `figure_sources.json → meta.input_sha256` 4 个阶段2输入 vs 实际 | 4/4 一致 |
| 原始 5 文件行数/国家数/年份/重复键/TOC 核对 | 全部一致：RT 致死 5,033/131/1969–2025；RT 非致死 4,932/126/1970–2025；NB 致死 9,176/153；NB 非致死 10,095/152；WORK 4,867/121；重复键均为 0 |
| `analysis_dataset.csv` | 692 × 89；70 国；1990–2025；无重复 (country, year) |
| 基础 `double_reported` | 520 / 54（未排除 EX）；与 `analytic_panel` 交集 `main_double_reported` 513 / 52 |
| 样本流 | base 692/70 → excluded 7/5（EX1 2, EX2 1, EX3 2, EX4 2）→ analytic 685/69 → main 513/52 → paired 503/50 |
| 敏感性样本 | 宽明示 629/60（paired 618/58）；双 Compensated 112/16；全分析 paired 671/67；保留 EX4 且 double-Reported 515/52（paired 505/50）；主口径 raw-positive 489/47；2010–2025 298/47 |
| 零值模式与零校正 | 基础致死 none 657 / female_zero 22 / both_zero 13；主口径 489 / 14 / 10；主口径非致死无零值；14 个 female_zero 与 (M+0.5)/(F+0.5) 一致；10 个主口径双零比值=1.0 |
| 重算状态 | fatal exact 154 / minor 361 / severe 29 / missing_work 118 / missing_counts 25 / undefined_pub_zero 5；nonfatal exact 443 / minor 98 / severe 24 / missing_work 118 / missing_counts 9；`work_denominator_unreliable` 31/14 全属 analytic |
| 编码与 identical 标志 | 原始注记→coverage/denom 交叉表逐类一致；Unspecified 50/38；coverage_pair analytic 513/112/36/22/2；同明示分母/参考组 analytic 297/39 与 232/38、main 218/28 与 194/32、paired 214/27 与 189/32；paired 两者同时 27/8 |
| 模型 / 稳健性 JSON | 主配对 503/50、RoR>1=491、几何均值 5.520152211044125（CSV 直接重算一致）；四个 bootstrap 均 499 有效；留一国家 5.37948–5.72640；≥3 年 38/485、≥5 年 32/465；同分母 214/27、同参考组 189/32 |
| 图件 | Figure1–4 PNG/TIFF 字节与像素（4320×5160 / 4320×2280 / 4320×5880 / 4320×4680）均与 `figure_sources.json` 一致 |

## 完整校验输出（2026-12-18 10:56）

```text
verify_reproducibility.py | Python 3.14.7 | pandas 3.1.1 | numpy 2.5.3
manifest SHA-256: c2c16b37b05c805ec61dc9fbec593bbf309e3237643ba2b45109ef92c1c04d87
PASS  manifest files: existence + bytes + SHA-256 :: 72/72 match
PASS  manifest summary counts/bytes self-consistent :: n_files=72, total_bytes=31148942
PASS  download_log.json bytes/SHA-256 vs raw files :: 3/3
PASS  counts_stage2.json sources.files bytes/SHA-256 vs actual files :: 5/5
PASS  figure_sources.json meta.input_sha256 vs actual stage-2 inputs :: 4/4
PASS  raw INJ_FATL_SEX_MIG_NB_A :: rows=9176, countries=153, years=1970–2025, duplicate keys=0, toc_match=True
PASS  raw INJ_NFTL_SEX_MIG_NB_A :: rows=10095, countries=152, years=1970–2025, duplicate keys=0, toc_match=True
PASS  raw INJ_WORK_SEX_MIG_NB_A :: rows=4867, countries=121, years=1970–2025, duplicate keys=0, toc_match=True
PASS  raw INJ_FATL_SEX_MIG_RT_A :: rows=5033, countries=131, years=1969–2025, duplicate keys=0, toc_match=True
PASS  raw INJ_NFTL_SEX_MIG_RT_A :: rows=4932, countries=126, years=1970–2025, duplicate keys=0, toc_match=True
PASS  analysis_dataset shape (692, 89) :: (692, 89)
PASS  no duplicate (country, year) in analysis_dataset
PASS  year range 1990–2025 :: 1990–2025
PASS  base countries = 70 :: 70
PASS  flag excluded_anomaly -> 7 country-years / 5 countries :: got 7/5
PASS  flag analytic_panel -> 685 country-years / 69 countries :: got 685/69
PASS  flag main_double_reported -> 513 country-years / 52 countries :: got 513/52
PASS  flag sens_explicit_repcomp -> 629 country-years / 60 countries :: got 629/60
PASS  flag sens_double_compensated -> 112 country-years / 16 countries :: got 112/16
PASS  flag sens_all_coverage -> 685 country-years / 69 countries :: got 685/69
PASS  flag sens_incl_EX4 -> 687 country-years / 69 countries :: got 687/69
PASS  flag work_denominator_unreliable -> 31 country-years / 14 countries :: got 31/14
PASS  flag double_reported -> 520 country-years / 54 countries :: got 520/54
PASS  anomaly rules EX1..EX4 counts :: {'EX4': 2, 'EX3': 2, 'EX1': 2, 'EX2': 1}
PASS  excluded country-years exactly EX1–EX4 list :: [('Czechia', 2010), ('El Salvador', 2009), ('El Salvador', 2010), ('Finland', 2009), ('Finland', 2010), ('Slovakia', 2008), ('South Africa', 2024)]
PASS  EX rows retained in CSV with analytic_panel=False
PASS  country lost entirely = South Africa
PASS  685 rows with empty anomaly_rule
PASS  sample main paired -> 503 / 50 :: got 503/50
PASS  sample main paired 2010-2025 -> 298 / 47 :: got 298/47
PASS  sample main raw-positive-only -> 489 / 47 :: got 489/47
PASS  sample wide explicit paired -> 618 / 58 :: got 618/58
PASS  sample analytic paired -> 671 / 67 :: got 671/67
PASS  sample EX4 retained & doubleReported paired -> 505 / 50 :: got 505/50
PASS  sens_incl_EX4 & double_reported rows = 515
PASS  sens_incl_EX4 rows = 687
PASS  EX4-inclusive flag includes 172 non-doubleReported rows (documented)
PASS  main: both-zero fatal=10, nonfatal=0 :: 10/0
PASS  main fatal female_zero = 14
PASS  base zero_pattern_fatal :: {'none': 657, 'female_zero': 22, 'both_zero': 13}
PASS  analytic zero_pattern_fatal :: {'none': 650, 'female_zero': 22, 'both_zero': 13}
PASS  base zero_pattern_nonfatal :: {'none': 691, 'both_zero': 1}
PASS  main zero_pattern_fatal :: {'none': 489, 'female_zero': 14, 'both_zero': 10}
PASS  main smoothed ratios non-missing for all 513 rows
PASS  analytic smoothed ratios non-missing for all 685 rows
PASS  main 14 female-zero fatal ratios = (M+0.5)/(F+0.5) with zero-rate missing count -> 0
PASS  main both-zero fatal smoothed ratios all equal 1.0
PASS  base both-zero nonfatal = Croatia 2009 ratio 1.0
PASS  recon_status_fatal dataset vs JSON :: {'minor_mismatch': 361, 'exact': 154, 'missing_work': 118, 'severe_mismatch': 29, 'missing_counts': 25, 'undefined_pub_zero': 5}
PASS  recon_status_nonfatal dataset vs JSON :: {'exact': 443, 'missing_work': 118, 'minor_mismatch': 98, 'severe_mismatch': 24, 'missing_counts': 9}
PASS  recomputed rate formula rec_fatal_Male = cases_fatal_male / workers_ref_male_thousands * 100 :: max abs diff=0
PASS  work_denominator_unreliable = 31 rows / 14 countries :: 14 countries
PASS  work_denominator_unreliable never excludes (all are analytic_panel=True)
PASS  analytic coverage_pair distribution :: {'Reported+Reported': 513, 'Compensated+Compensated': 112, 'Unspecified_both': 36, 'Mixed': 22, 'Other_explicit': 2}
PASS  main coverage_pair all Reported+Reported
PASS  analytic identical-explicit flags :: denom=(297, 39), refgroup=(232, 38)
PASS  main identical-explicit flags :: denom=(218, 28), refgroup=(194, 32)
PASS  main paired identical-explicit flags :: denom=(214, 27), refgroup=(189, 32)
PASS  main paired both explicit & identical = 27 rows / 8 countries :: (27, 8)
PASS  main refgroup_same_explicit includes 3 identical other_explicit (wage earners) rows :: 3
PASS  raw->cov_code crosswalk fatal :: {('(missing)', 'Unspecified'): 50, ('Compensated injuries', 'Compensated'): 113, ('Nonstandard coverage of occupational injuries', 'Other_explicit_nonstandard'): 2, ('Reported injuries', 'Reported'): 527}
PASS  raw->cov_code crosswalk nonfatal :: {('(missing)', 'Unspecified'): 38, ('Compensated injuries', 'Compensated'): 121, ('Nonstandard coverage of occupational injuries', 'Other_explicit_nonstandard'): 2, ('Reported injuries', 'Reported'): 529, ('Reported injuries in construction projects only', 'Other_explicit_reported_restricted'): 2}
PASS  raw->denom_code rule reproduces dataset fatal :: mismatched distinct pairs=0
PASS  raw->denom_code rule reproduces dataset nonfatal :: mismatched distinct pairs=0
PASS  fatal: Unspecified count equals missing coverage raw :: 50
PASS  nonfatal: Unspecified count equals missing coverage raw :: 38
PASS  model H1 main: n_pairs=503, n_countries=50, RoR>1=491 :: 503/50/491
PASS  model H1 main geometric_mean_ror=5.520152211044125 :: 5.520152211044125
PASS  recomputed exp(mean ln RoR) from analysis_dataset equals H1 main :: 5.520152211044
PASS  recomputed main paired RoR>1 count = 491 :: 491
PASS  all four main bootstrap outputs have 499 valid replicates :: {'A1_fatal': 499, 'A2_fatal_interaction': 499, 'B1_fatal_comp_grp_interaction': 499, 'B2_fatal_comp_row_interaction': 499}
PASS  model samples.main_double_reported :: {'country_years': 513, 'countries': 52, 'paired_valid_country_years': 503, 'paired_countries': 50}
PASS  model samples.double_compensated 112/16/112 :: {'country_years': 112, 'countries': 16, 'paired_valid_country_years': 112, 'paired_countries': 16, 'paired_raw_positive_country_years': 110}
PASS  model samples.wide_explicit_repcomp 629/618/58 :: {'country_years': 629, 'countries': 60, 'paired_valid_country_years': 618, 'paired_countries': 58}
PASS  model samples.analytic_all_coverage paired 671/67 :: {'country_years': 685, 'countries': 69, 'paired_valid_country_years': 671, 'paired_countries': 67}
PASS  model samples.incl_EX4_double_reported 515/505/50 :: {'country_years': 515, 'countries': 52, 'paired_valid_country_years': 505, 'paired_countries': 50}
PASS  model samples.main_raw_positive_only 489/47 :: {'country_years': 489, 'countries': 47}
PASS  model meta seed=20261218, n_boot=499
PASS  robustness same-explicit-denominator H1 = 214/27 :: 214/27
PASS  robustness same-explicit-reference-group H1 = 189/32 :: 189/32
PASS  jackknife geometric mean RoR range 5.37948–5.72640 :: 5.37948–5.72640
PASS  minimum-years subsets: >=3y 38/485, >=5y 32/465 :: 38/485, 32/465
PASS  robustness full H1 equals model H1 geometric mean
PASS  obs_status JSON meta hashes match five raw files + analysis_dataset.csv
PASS  raw files: non-empty obs_status.label rows = 15 total (7 fatal NB Unreliable + 3 nonfatal NB Break in series + 5 fatal RT Unreliable; WORK & nonfatal RT lack column) :: {'INJ_FATL_SEX_MIG_NB_A': 7, 'INJ_NFTL_SEX_MIG_NB_A': 3, 'INJ_WORK_SEX_MIG_NB_A': None, 'INJ_FATL_SEX_MIG_RT_A': 5, 'INJ_NFTL_SEX_MIG_RT_A': None}
PASS  obs_status JSON file_inventory flagged counts/column presence match raw files
PASS  obs_status detail: 15 flagged rows, all in_* flags false
PASS  obs_status: flagged (country, year) keys do not intersect the 692 analysis_dataset keys :: n_intersect=0
PASS  obs_status: 0 flagged rows in 692 / main 513 / paired 503
PASS  analysis_dataset obs_status_fatal/nonfatal all blank in 692 rows (reflect only entered rate-file rows; do not inherit raw NB flags)
PASS  obs_status exclusion sensitivity: empty exclusion set; 692->692 and 513->513 unchanged
PASS  obs_status H1 unchanged: 503/50, geometric mean RoR identical to main model
PASS  obs_status A1/A2 delta vs task-25 baseline <= 2.3e-14 :: max abs delta=1.621e-14 over 10 terms
PASS  obs_status conclusion flags: 15 rows, 0 entered, exclusion set empty, main results need no rerun
PASS  manifest includes canonical v0.4, historical v0.3, obs_status files, revision_notes_v04 and review_copy_v04 deliverables :: missing=[]
PASS  figure figure1: PNG/TIF bytes + pixels match figure_sources.json :: [4320, 5160]
PASS  figure figure2: PNG/TIF bytes + pixels match figure_sources.json :: [4320, 2280]
PASS  figure figure3: PNG/TIF bytes + pixels match figure_sources.json :: [4320, 5880]
PASS  figure figure4: PNG/TIF bytes + pixels match figure_sources.json :: [4320, 4680]
SUMMARY: 99 passed, 0 failed, 99 checks
```

注：本日志是在清单冻结后写入的说明文件，未列入 `Data_and_code_manifest.json`（避免自引用）；清单与其余 72 个文件此后未改动。
