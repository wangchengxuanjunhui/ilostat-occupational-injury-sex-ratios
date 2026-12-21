# ILOSTAT 阶段2：原始 obs_status 标记核查与剔除敏感性分析

- 日期：2026-12-18（Asia/Shanghai）｜任务：task-37｜执行：ilostat-stage2
- 输入（只读）：`raw/INJ_FATL_SEX_MIG_NB_A.csv`、`raw/INJ_NFTL_SEX_MIG_NB_A.csv`、`raw/INJ_WORK_SEX_MIG_NB_A.csv`、`_src/cluster/paper-radar/_cache/INJ_FATL_SEX_MIG_RT_A.csv`、`_src/cluster/paper-radar/_cache/INJ_NFTL_SEX_MIG_RT_A.csv`、`analysis_dataset.csv`、`模型结果.json`。
- 本任务只新增：`obs_status敏感性.py`、`obs_status敏感性结果.json`、本报告；**未修改** `analysis_dataset.csv`（SHA256 前缀 `1f47282fecbc65a9` 未变）与任何旧模型结果。
- **结论：原始文件确实存在 15 行非空 `obs_status.label`，但它们全部在 692 行基础联合面板之外（0 行进入 692、0 行进入主口径 513、0 行进入配对有效 503）。原因是相关原始值本身缺失（10 行 Unreliable，obs_value=NaN）或对应的率文件没有该年数据（Moldova 2011，3 行 Break in series 计数有值但 RT 率缺失）。因此保守剔除任一被标记国家—年对主样本的排除集合为空，H1 与 A1/A2 重新拟合结果与主分析逐位一致（变化 <2e-14，等价于 0）；主结果无需重跑，仅需在数据文档/Limitations 如实说明。**

## 一、原始文件与列核对（实际路径）

| 文件（实际路径） | 行数 | 是否有 `obs_status.label` | 原始 status 分布 | 被标记行数 | 其中 obs_value 缺失 |
|---|---:|---|---|---:|---:|
| `论文流水线/阶段2-ILOSTAT/raw/INJ_FATL_SEX_MIG_NB_A.csv` | 9,176 | 是 | 空白 9,169；Unreliable 7 | 7 | 7 |
| `论文流水线/阶段2-ILOSTAT/raw/INJ_NFTL_SEX_MIG_NB_A.csv` | 10,095 | 是 | 空白 10,092；Break in series 3 | 3 | 0 |
| `论文流水线/阶段2-ILOSTAT/raw/INJ_WORK_SEX_MIG_NB_A.csv` | 4,867 | **否**（9 列） | 无该列 | — | — |
| `_src/cluster/paper-radar/_cache/INJ_FATL_SEX_MIG_RT_A.csv` | 5,033 | 是 | 空白 5,028；Unreliable 5 | 5 | 5 |
| `_src/cluster/paper-radar/_cache/INJ_NFTL_SEX_MIG_RT_A.csv` | 4,932 | **否**（9 列） | 无该列 | — | — |

合计：**15 行**非空 `obs_status.label`（7 + 3 + 5），全部来自 Migrant status: Total、sex ∈ {Female, Total, Male}；其余 34,088 行均为空白或文件无该列。五个文件的实际路径均已由脚本 `os.path.exists` 验证，原始件 SHA256 记录于 JSON `meta.raw_file_hashes`。

**`analysis_dataset.csv` 自身的 obs_status 列**：`obs_status_fatal` 692 行全部空白；`obs_status_nonfatal` 692 行全部空白。原因核对：① `obs_status_fatal` 在 task-24 构建时取自 RT 致死率文件的 Male 行（按性别注释一致性取 Male）；RT 致死率文件唯一 5 个 Unreliable 标记均在 Female 行且 obs_value 缺失，这些国家—年因女性致死率缺失不能进入要求男女两性率齐全的联合面板，故入样行全部空白；② RT 非致死率文件本身**没有** `obs_status.label` 列；③ 原始 NB 计数文件的 `obs_status.label` 在 task-24 构建时**未并入** `analysis_dataset.csv`。因此“analysis_dataset 的 obs_status 两列全空”不能解读为“原始文件没有 obs_status 标记”——这是本次核查确认的文档化缺口，但不影响任何已入样主分析行。

**obs_status 含义说明**：本阶段未另行查阅 ILOSTAT 元数据字典对 `Unreliable` / `Break in series` 的正式统计定义，只按原始 `obs_status.label` 字面值及同行 `note_indicator`（Moldova 2011 明确含 `Break in series: Methodology revised`）记录；不推断 `Unreliable` 的具体统计含义或处理规则。

## 二、15 行原始标记逐项匹配分析样本

匹配键：原始 `ref_area.label` + `time`（年）对应 `analysis_dataset.csv` 的 `country` + `year`，并检查 sex/classif1；基础联合面板= `analysis_dataset.csv` 全部 692 国家年，主口径= `main_double_reported=TRUE` 513，配对有效=主口径内非 both_zero 且两性/两结局比值有效 503。

| 来源指标文件 | 国家 | 性别 | Migrant 类别 | 年份 | 行数 | obs_status | obs_value | 在 692 / 513 / 503 | 未入样原因 |
|---|---|---|---|---|---:|---|---|---|---|
| raw `INJ_FATL_SEX_MIG_NB_A`（致死案件数） | New Zealand | Female | Total | 1996, 1997, 1999, 2000, 2002, 2006, 2007 | 7 | Unreliable | 全部缺失（NaN） | **0 / 0 / 0** | 女性致死案件数缺失；同国同年 RT 率文件也无这些年份的行（RT 同年行数 0） |
| cache `INJ_FATL_SEX_MIG_RT_A`（致死率） | United Kingdom of Great Britain and Northern Ireland | Female | Total | 1996, 1997, 1998, 1999, 2000 | 5 | Unreliable | 全部缺失（NaN） | **0 / 0 / 0** | 女性致死率缺失；联合面板要求同国同年男、女率均非缺失，故不能进入 |
| raw `INJ_NFTL_SEX_MIG_NB_A`（非致死案件数） | Republic of Moldova | Female / Male / Total | Total | 2011 | 3（F 108、M 317、Total 425） | Break in series（note：Methodology revised） | **有值**：Female 108、Male 317、Total 425 | **0 / 0 / 0** | 计数存在且有值，但 RT 致死率与非致死率文件均无 Moldova 2011 行（RT 率年份由 2010 跳至 2013）；无对应官方率进入联合面板 |

- 汇总：**被标记原始行 15；按国家—年去重 13 个（New Zealand 7 年 + United Kingdom 5 年 + Republic of Moldova 2011 年 = 13 个国家—年）**；其中在 `analysis_dataset` 692 中的国家—年 **0**、主口径 513 中 **0**、配对有效 503 中 **0**。
- 说明：JSON `sample_matching_and_exclusion` 中 `flagged_keys_in_analysis_dataset_692=[]`、`n_flagged_rows_in_analysis_dataset_692=0`、`n_flagged_rows_in_main_513=0`、`n_flagged_rows_in_paired_503=0`。
- 性别特异性检查：致死标的标记均为 Female 单行且值缺失；UK 的 RT 致死率同年仍有 Total/Male 非标记值（每年 3 行，其中 Female 缺失），因主面板需女性率非缺失而被排除。Moldova 2011 的 Break in series 同时标记 Total/Male/Female 三行（全性别），且无 RT 率。因此不存在“仅单一性别被标记但仍进入主分析”的情况，无需做仅对应性别的额外剔除（该敏感性集合同样为空）。

## 三、保守剔除敏感性：重新计算 H1 / A1 / A2

**规则**：保守剔除任一被原始 `obs_status` 标记的行所对应的国家—年（Unreliable 或 Break in series 均排除）；若仅单一性别被标记但国家—年仍有效，则同时做“整国家—年排除”与“仅排除该性别/该结局”两种敏感性。实际执行结果：被标记国家—年与 692 联合面板的交集为**空集**，故整国家—年排除集合、性别特异性排除集合均为空；剔除前后 `analysis_dataset` 行数 692→692、主口径 513→513、配对 503→503、国家数 50→50。用与国家聚类 CR1 相同的估计量（国家 FE within OLS + CR1，df=G−1；与 task-25 内部校验差 <1e-14）重算：

| 估计量 | 主分析（task-25/26） | 剔除 obs_status 标记后（task-37） | 差值（after − before） |
|---|---:|---:|---:|
| **H1：配对 n / 国家** | 503 / 50 | **503 / 50** | 0 / 0 |
| H1：mean log RoR（CR1 SE） | 1.7084 (0.0785) | **1.7084 (0.0785)** | 0 |
| H1：t (df=49)；p | 21.75；7.96e-27 | 21.75；7.96e-27 | 0 |
| **H1：几何均值 RoR（95%CI）** | **5.5202（4.7141–6.4640）** | **5.5202（4.7141–6.4640）** | 0 |
| H1：中位 RoR；RoR>1 n（%） | 5.6508；491（97.61%） | 5.6508；491（97.61%） | 0 |
| A1：fatal β（SE）；exp；p | 1.7084 (0.0806)；5.520；2.53e-26 | **1.7084 (0.0806)；5.520；2.53e-26** | <1e-14 |
| A1：year_c β；p | −0.0101；0.0385 | −0.0101；0.0385 | <1e-14 |
| A2：fatal@2010 β（SE）；exp；p | 1.6865 (0.0798)；5.401；2.91e-26 | **1.6865 (0.0798)；5.401；2.91e-26** | <2e-14 |
| A2：year_c（非致死斜率）β；p | −0.0172；0.00184 | −0.0172；0.00184 | <1e-15 |
| A2：fatal×year_c（趋势差）β（SE）；exp；p | +0.0142 (0.0053)；1.014；0.0103 | **+0.0142 (0.0053)；1.014；0.0103** | <1e-15 |

- **变化量级**：样本量与所有关键估计的差值为 0（数值浮点误差 ≤2.3e-14，bootstrap/聚类 SE 通过相同的 within+CR1 代码原样重现）；置信区间、p 值、RoR>1 比例均不变。
- **是否改变结论**：否。H1 的致死 vs 非致死强差距（几何均值 RoR 5.52，95%CI 4.71–6.46）、A1 平均致死差距（exp 5.52，p=2.53e-26）与 A2 趋势差（+0.0142 log/年，p=0.0103）均与主分析完全一致。
- **是否需重跑主结果**：不需要（`need_rerun_main_results=false`）；任务25的模型文件、任务26的稳健性文件及 `analysis_dataset.csv` 保持原样即可。

## 四、Limitations 建议写法与数据文档修订

**建议写入 Limitations（中性、具体、只写一次）**：

> “原始 ILOSTAT 文件中 `obs_status` 非空的记录共 15 行：致死案件数（New Zealand 女性 1996–2007 中 7 个年份）与致死率（United Kingdom 女性 1996–2000）标记为 `Unreliable` 且观测值缺失，非致死案件数（Republic of Moldova 2011 的 Total/Male/Female 三行）标记为 `Break in series`（方法学修订）但相应年份率未发布。上述记录均不满足联合面板男、女率与两结局齐全的入选条件，故 0 行进入 692 国家年联合面板、0 行进入主口径 513 或配对 503；排除这些标记的敏感性分析样本与主分析完全相同，H1 与 A1/A2 结果变化为 0。`analysis_dataset.csv` 的 `obs_status_fatal/nonfatal` 列仅反映已入样率文件行的状态（均为空白），未继承原始案件数文件的 `obs_status`；按原始标签与 `note_indicator` 记录，未另行调用 ILOSTAT 元数据字典定义。”

若期刊要求更短，可用：

> “原始文件包含 15 行 `obs_status` 标记（10 行 `Unreliable` 观测值缺失，3 行 Moldova 2011 `Break in series` 等），均因缺失值或同年无已发布率而未进入主分析面板；排除这些标记不改变任何估计。`analysis_dataset` 的 `obs_status` 列未继承案件数文件的标记，属于数据管理限制，不影响主结果。”

**数据管理/复现建议（不改旧结果，仅供后续版本）**：① 在数据字典与 README 中明确记录原始四个/五个文件的 `obs_status` 计数与“未入样”原因，避免读者误以为“原始无标记”；② 未来重建 `analysis_dataset.csv` 时，除率文件外一并保留 NB 计数文件的 `obs_status_fatal_nb`/`obs_status_nonfatal_nb` 及 ET/原始行来源键，保证任何标记可在面板中审计；③ 当前 `obs_status_fatal` 列来自率文件 Male 行，若原始率文件男女状态不同（本次联合面板内男女注释一致、且 UK Female 缺失未入样），建议逐性别保留状态并记录取值规则。

## 五、复现与文件清单

| 文件 | 说明 |
|---|---|
| `obs_status敏感性.py` | 读取五个原始文件与 `analysis_dataset.csv`/`模型结果.json`，提取 `obs_status.label` 非空行，按国家—年/性别匹配 692/513/503 样本，重算剔除后 H1/A1/A2；只写 `obs_status敏感性结果.json` |
| `obs_status敏感性结果.json` | 全部核查与敏感性结果：文件级 `obs_status` 分布、数据集 obs 列、15 行逐行明细、按国家/性别/年份汇总、样本匹配计数、空排除集、剔除后 H1/A1/A2 估计、与 task-25 基线差值、结论与 Limitations 建议句 |
| `obs_status敏感性分析.md` | 本报告 |

运行：`python -X utf8 论文流水线/阶段2-ILOSTAT/obs_status敏感性.py`（依赖 numpy、pandas、scipy、statsmodels；约数秒）。原始件与 `analysis_dataset.csv` 的 SHA256 已记录于 JSON `meta`。未改动的旧文件包括：`analysis_dataset.csv`、`模型结果.json`、`模型结果.md`、`model.py`、`稳健性补充结果.json` 等。