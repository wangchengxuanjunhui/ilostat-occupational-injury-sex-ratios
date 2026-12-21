# obs_status 核查结论与 v0.4 同步（task-37 / task-40）

- **日期**：2026-12-18（Asia/Shanghai）｜**本文件任务**：task-40（只写 `阶段3-ILOSTAT/reproducibility/`）。
- **依据**：`阶段2-ILOSTAT/obs_status敏感性分析.md`、`obs_status敏感性结果.json`、`obs_status敏感性.py`（task-37 新增，旧 `analysis_dataset.csv`、`模型结果.json` 等均未改动）；`Manuscript_draft_v0.4.md`、`Revision_notes_v0.4.md`（task-38，仅 Methods 2.6 与 Limitations 各增一段 obs_status 披露，无其他修改）。
- **定位**：补充 Codebook §2.5、§7、§9 中关于 `obs_status` 的说明。task-36 时查见 `analysis_dataset.csv` 两列全空，现经 task-37 核实：**原始文件确有 15 行非空标记，但全部在 692 基础联合面板之外**，保守剔除敏感性结果与主分析相同。

## 1. 原始文件中的 obs_status（task-37 实测，本包校验脚本复核）

| 指标文件 | 行数 | obs_status.label 列 | 非空标记 | 标记行 obs_value 缺失 | 标记行 |
|---|---:|---|---:|---:|---|
| raw `INJ_FATL_SEX_MIG_NB_A`（致死案件数） | 9,176 | 有 | 7 行 `Unreliable` | 7 / 7 | New Zealand，Female，Migrant Total，1996、1997、1999、2000、2002、2006、2007 |
| raw `INJ_NFTL_SEX_MIG_NB_A`（非致死案件数） | 10,095 | 有 | 3 行 `Break in series` | 0 / 3（计数 108/317/425 有值） | Republic of Moldova 2011，Female / Male / Total 各 1 行 |
| raw `INJ_WORK_SEX_MIG_NB_A`（参考人群） | 4,867 | **无**（9 列） | — | — | — |
| cache `INJ_FATL_SEX_MIG_RT_A`（致死率） | 5,033 | 有 | 5 行 `Unreliable` | 5 / 5 | United Kingdom of Great Britain and Northern Ireland，Female，Migrant Total，1996–2000 |
| cache `INJ_NFTL_SEX_MIG_RT_A`（非致死率） | 4,932 | **无**（9 列） | — | — | — |

- 合计 **15 行非空标记**（7 + 3 + 5），按国家—年去重为 **13 个**（New Zealand 7 年、United Kingdom 5 年、Republic of Moldova 2011 年）。全部来自 `Migrant status: Total`；其余 34,088 个原始数据行空白、文件或列不存在。
- 显著性：7 行 fatal NB 与 5 行 fatal RT 均为 Female 单性别标记且观测值缺失 → 不满足“同年同国男、女两性官方率均非缺失”的联合入选条件；Moldova 2011 的 3 行计数虽有值，但 RT 致死/非致死率文件均无该年行（RT 率年份由 2010 跳至 2013），无对应官方率 → 同样不入联合面板。**不存在“仅单一性别被标记但仍进入主分析”的行**，故整国家—年排除与仅该性别/结局排除两种敏感性集合均为空集。
- 含义说明：未另行查阅 ILOSTAT 元数据字典对 `Unreliable` / `Break in series` 的正式统计定义；仅按原始 `obs_status.label` 字面值与同行 `note_indicator`（Moldova 2011 含 `Break in series: Methodology revised`）记录，不推断 `Unreliable` 的具体统计含义或处理规则。

## 2. 样本匹配：15 个原始标记行 0 条进入 692 / 513 / 503

匹配键为原始 `ref_area.label` + `time`（对应 `analysis_dataset` 的 `country` + `year`）并检查 sex/classif1：

- `obs_status敏感性结果.json → sample_matching_and_exclusion`：`n_flagged_rows_total=15`；`n_flagged_rows_in_analysis_dataset_692=0`；`n_flagged_rows_in_main_513=0`；`n_flagged_rows_in_paired_503=0`；`flagged_keys_in_analysis_dataset_692=[]`；相应国家—年计数全为 0。
- 本包 `verify_reproducibility.py` 独立核对：15 条 `flagged_rows_detail` 的 `in_analysis_dataset_692` / `in_main_double_reported_513` / `in_paired_valid_503` 均为 false；其 `(ref_area, time)` 键与 `analysis_dataset.csv` 的 `(country, year)` 集合交集为空；原始文件实测非空 `obs_status.label` 计数与 JSON 和上表一致。
- 因无被标记行入样，“保守剔除任一被标记国家—年”的集合 `excluded_country_years=[]`：剔除前后样本量均为 692 → 692、main_double_reported 513 → 513、配对有效 503 → 503（50 国）。

## 3. 剔除敏感性：H1 / A1 / A2 与主分析一致（变化 ≤2.3×10⁻¹⁴）

- **H1**（主配对 503 / 50）：剔除前后 `geometric_mean_ror` 均 = 5.520152211044125；`n_pairs` 503 / 50 不变；`delta_geometric_mean_ror = 0.0`；CR1 SE、t(df=49)、p 与 RoR>1 比例（491/503）不变。
- **A1 / A2**（`vs_task25_baseline`）：各系数与 SE 的 after−before 差值绝对值最大约 **2.3×10⁻¹⁴**（A1 fatal β 差 1.11×10⁻¹⁴、A2 fatal@2010 β 差 −1.62×10⁻¹⁴；其他项量级 10⁻¹⁵–10⁻¹⁶；均在浮点误差内）。关键文字值：A1 fatal β 1.7084（SE 0.0806, exp 5.520, p=2.53×10⁻²⁶）；A2 fatal@2010 β 1.6865（SE 0.0798, exp 5.401）；A2 fatal×year_c β +0.0142（SE 0.0053, p=0.0103）——与 task-25/26 主结果一致。
- **结论**：`exclusion_set_empty=true`、`need_rerun_main_results=false`；主结果无需重跑，`analysis_dataset.csv` 与 `模型结果.json` 保持原样（`analysis_dataset.csv` SHA-256 前缀 `1f47282fecbc65a9` 未变）。

## 4. 派生 obs_status 两列的真实含义

- `analysis_dataset.csv` 的 `obs_status_fatal` 与 `obs_status_nonfatal` 在 692 行全为空白（NaN），但**不能**解读为“原始文件没有 obs_status 标记”：
  1. `obs_status_fatal` 在 task-24 构建时（`build_stage2.py` L121）取自 RT 致死率文件的 **Male 行**；RT 致死率文件的 5 个 `Unreliable` 标记全部在 **Female** 行且值缺失，这些国家—年因女性率缺失本就不入联合面板 → 入样 Male 行的状态全为空白。
  2. RT 非致死率文件本身**没有** `obs_status.label` 列（9 列）→ `obs_status_nonfatal` 全空。
  3. 原始 NB 计数文件的 `obs_status.label` 在 task-24 构建时**未并入** `analysis_dataset.csv`（`build_stage2.py` 只从 RT Male 行取 obs_status）。
- 因此派生两列**只反映进入面板的率文件行（取自 Male 行）的状态，均为空白；不继承原始案件数文件的 obs_status，也不代表原始文件无标记**。这是现有流程的文档化/数据管理限制，不影响任何已入样主分析行或主估计；后续重建数据集时应另行保留 NB 与逐性别状态列（见 `obs_status敏感性分析.md` §4 建议，本包不改旧数据）。

## 5. 与稿件 v0.4 的同步

- 当前 canonical 稿件为 `论文流水线/阶段3-ILOSTAT/Manuscript_draft_v0.4.md`（SHA-256 见 `Data_and_code_manifest.json` 的 `manuscript_v04`）；`Manuscript_draft_v0.3.md` 作为历史版本保留（`manuscript_v03`）。
- v0.3 → v0.4 仅三处编辑（`Revision_notes_v0.4.md` §1、§3）：版本头；Methods 2.6 新增 **Observation-status flags.** 段；Limitations 末尾新增一段（含“H1 and Model A1/A2 estimates differing only within floating-point error (≤2.3 × 10⁻¹⁴)”与“derived obs_status columns reflect only the rate rows that entered the panel and do not inherit labels from the original case-count files”）。摘要、正文其他数字、表、图、参考文献、声明均未改。
- 本包只记录与校验上述来源与哈希，未改稿件、原始数据、旧 review 目录或阶段2输出。

## 6. 复核命令与文件

```bash
python -X utf8 论文流水线/阶段2-ILOSTAT/obs_status敏感性.py   # 只写 obs_status敏感性结果.json；约数秒
python -X utf8 论文流水线/阶段3-ILOSTAT/reproducibility/verify_reproducibility.py   # 只读核验全部清单与 obs_status 结论
```

清单新增：`obs_status敏感性.py`、`obs_status敏感性结果.json`、`obs_status敏感性分析.md`、`obs_status_resolution.md`（本文件）、`Manuscript_draft_v0.4.md`、`Revision_notes_v0.4.md`、`review_copy_v04/` 交付物（docx、pdf、typeset_report_v04.md）及其 build 下非页面中间文件。v0.3 旧记录保留。最终校验结果见 `verification_log.md`。
