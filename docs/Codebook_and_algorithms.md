# Codebook and algorithms — ILOSTAT fatal vs non-fatal occupational injury sex-ratio analysis

- **定位**：本文件是 RECORD 6.1 / 6.2 / 7.1 / 12.2 / 22.1 的补充材料，只读梳理既有脚本与输出，**不改稿件、原始数据或既有结果**。
- **写作日期**：2026-12-18（Asia/Shanghai）｜任务：task-36｜写域：`论文流水线/阶段3-ILOSTAT/reproducibility/`。
- **代码行号口径**：以下 `build_stage2.py` 行号指 `论文流水线/阶段2-ILOSTAT/build_stage2.py`（420 行）；`model.py` 指同目录 304 行脚本；`稳健性补充.py` 指同目录 174 行脚本；`make_figures.py` 指 `阶段3-ILOSTAT/figures/make_figures.py`。文件哈希见 `Data_and_code_manifest.json`。
- **可复现性边界**：本包未重跑构建、模型或作图脚本（避免覆盖既有产出）；`verify_reproducibility.py` 做只读哈希与关键计数核对，结果见 `verification_log.md`。

## 0. 一句话流程

ILOSTAT 公开 R API → 5 个指标 CSV（`RT` 已发布率 ×2；`NB` 案件数 ×2；`WORK` 参考人群千人 ×1）→ `build_stage2.py` 取 `Migrant status: Total`、按 (国家, 年) 透视男/女/Total → 致死率与非致死率内连接、四格（男/女×致死/非致死）均非缺失 → **基础联合面板 692 国家-年 / 70 国（1990–2025）** → 率-计数-分母重算与 EX1–EX4 异常规则排除 7 行/5 国（其中 South Africa 仅此一年，整国退出）→ **全部分析面板 685 / 69** → 限定 `main_double_reported`（两结局 coverage 均 = Reported）513 / 52 → 比值汇总/配对模型剔除两性双零 10 行（均为致死）→ **主配对样本 503 / 50**。

## 1. 原始输入文件与字段

| 指标 ID | 角色 | 原始数据行 / 国家 | 年份 | 存放位置 | 取值单位 |
|---|---|---:|---|---|---|
| INJ_FATL_SEX_MIG_RT_A | 官方已发布致死率 | 5,033 / 131 | 1969–2025 | `_src/cluster/paper-radar/_cache/`（上游 round-002 缓存；阶段2 只读） | 每 100,000 名工人 |
| INJ_NFTL_SEX_MIG_RT_A | 官方已发布非致死率 | 4,932 / 126 | 1970–2025 | 同上 | 每 100,000 名工人 |
| INJ_FATL_SEX_MIG_NB_A | 致死案件数 | 9,176 / 153 | 1970–2025 | `阶段2-ILOSTAT/raw/`（download_ilostat.py 下载） | 案件数（人） |
| INJ_NFTL_SEX_MIG_NB_A | 非致死案件数 | 10,095 / 152 | 1970–2025 | 同上 | 案件数（人） |
| INJ_WORK_SEX_MIG_NB_A | 参考人群人数 | 4,867 / 121 | 1970–2025 | 同上 | 千人（thousands） |
| ilostat_toc.csv | 目录元数据 | — | — | 上游缓存 | 仅用于核对 n.records / n.ref_area |

- 关键列（`build_stage2.py` L59–65、L87–124 实际使用）：`ref_area.label`（国名，ILOSTAT 标签）、`time`（年）、`sex.label`（Male / Female / Total；另有 Other 未用）、`classif1.label`（移民身份；仅取精确字符串 `'Migrant status: Total'`）、`obs_value`（数值）、`note_indicator.label` 与 `note_source.label`（自由文本注记）、`source.label`（数据来源标签）、`obs_status.label`（仅部分文件有：RT 致死、NB 致死、NB 非致死）。
- 三个 NB/WORK 文件的下载 URL 模式：`https://rplumber.ilo.org/data/indicator/?id=<ID>&type=label&format=.csv`（匿名 GET，`download_ilostat.py` L6–7）；下载日志 `download_log.json`。RT 两文件与 TOC 为阶段1 round-002 缓存（2026-12-18 09:00–09:03），`download_ilostat.py` 不下载它们。
- 文件级核对：`build_stage2.py` L68–84 比对行数/国家数与 TOC 的 `n.records`/`n.ref_area`；5/5 一致（`counts_stage2.json → sources.files.*.toc_rows_match`）。
- 重复记录：原始 5 文件全文件按 `(ref_area.label, time, sex.label, classif1.label)` 的重复键均为 0（`verify_reproducibility.py` 只读实测）。注意：`wide_vals` 使用 `pivot_table(..., aggfunc='first')`（L88–93），若上游出现重复行会静默取第一条，代码本身无重复断言。

## 2. 派生分析数据集变量字典（`analysis_dataset.csv`，692 行 × 89 列）

区县/国家-年变量由 `build_stage2.py` L317–326 导出并重命名；原始字段与代码字段同名保留。缺失数值一律为 NaN（CSV 空）；缺失文本注记在 `*_raw` 中为 NaN、在代码列中为 Unspecified/unspecified。

### 2.1 标识与国家-年官方率（单位：每 100,000 工人；来自 RT 文件，`obs_value`）

| 字段 | 含义 | 来源/规则 | 代码行 |
|---|---|---|---|
| `country` | 国家标签（`ref_area.label`） | ILOSTAT 标签原文 | L318 |
| `year` | 日历年（`time`） | 整数 1990–2025（基础面板） | L318 |
| `rate_fatal_male`, `rate_fatal_female`, `rate_fatal_total` | 官方已发布致死率（男/女/Total） | RT 致死文件，`classif1=Total`，`sex.label` 对应；男/女均非缺失才入面板 | L87–99, L318 |
| `rate_nonfatal_male`, `rate_nonfatal_female`, `rate_nonfatal_total` | 官方已发布非致死率（男/女/Total） | RT 非致死文件，同上 | L87–99, L318 |

### 2.2 案件数与参考人群（仅用于核对/异常回查/WORK 可用性；不替换官方率）

| 字段 | 含义 | 来源/规则 | 代码行 |
|---|---|---|---|
| `cases_fatal_male`, `cases_fatal_female`, `cases_fatal_total` | 官方致死案件数 | NB 致死文件 `obs_value`（`sex.label` × Total） | L101–106, L318 |
| `cases_nonfatal_male`, `cases_nonfatal_female`, `cases_nonfatal_total` | 官方非致死案件数 | NB 非致死文件 | 同上 |
| `workers_ref_total_thousands`, `workers_ref_male_thousands`, `workers_ref_female_thousands` | 参考人群人数，**千人** | INJ_WORK 文件；缺失为 NaN | 同上 |

### 2.3 性别比、比值比与零值处理（派生）

| 字段 | 含义/公式 | 取值范围/缺失 | 代码行 |
|---|---|---|---|
| `ratio_fatal_raw`, `ratio_nonfatal_raw` | 官方率直接相除 `Male_rate / Female_rate`；女率为 0 且男率>0 为 `inf`；两性率均 0 为 NaN | 正数 / `inf` / NaN | L201–205 |
| `ratio_fatal`, `ratio_nonfatal` | 分析用性别比：两性率均>0 时 = raw；出现零值时用计数 Haldane–Anscombe `(male_cases+0.5)/(female_cases+0.5)`；两性双零时结果为 1.0（标记 both_zero，汇总剔除）；若零值校正所需计数仍缺失 → NaN（本数据无此情况） | >0；无缺失（基础 692 行均有值） | L201–221 |
| `ratio_method_fatal`, `ratio_method_nonfatal` | `raw` 或 `haldane_anscombe_counts`（后者含 both_zero 行，即使比值=1） | 基础 692：fatal raw 657 / HA 35；nonfatal raw 691 / HA 1（Croatia 2009 双零） | L208–218 |
| `zero_pattern_fatal`, `zero_pattern_nonfatal` | `none`（两性率均>0）/ `female_zero`（M>0,F=0）/ `male_zero`（M=0,F>0；未观测）/ `both_zero`（M=F=0） | 基础 fatal：none 657 / female_zero 22 / both_zero 13；基础 nonfatal：none 691 / both_zero 1（Croatia 2009） | L206–207 |
| `both_zero_fatal`, `both_zero_nonfatal` | 布尔，两性官方率均为 0；比值汇总与配对样本排除，单列其行数 | 见上 | L220 |
| `ratio_of_ratios` | = `ratio_fatal / ratio_nonfatal`（同一国家-年）；>1 表示致死性别比高于非致死 | 正数 | L222 |
| `log_ratio_fatal`, `log_ratio_nonfatal`, `log_ratio_of_ratios` | 自然对数 | 实数 | L219, L223 |

零值处理适用条件（`add_ratio` L201–221）：仅当同一国家-年的官方率出现 0（`zero_pattern != 'none'`）才进入校正分支；两性均>0 时从不校正。若某性别官方率恰为 0 而该性别 NB 计数缺失，则把该性别案件数视为 0（L212–214，仅此条件）；若阳性性别 NB 计数仍缺失则该行比值 NaN（L215–216）。主口径 503 配对中 14 行致死比为零校正（全部 female_zero），489 行 raw-positive；主口径 10 行致死双零比值为 1.0（逐行核查：Monaco 2025；Netherlands Antilles 1995–1997, 1999；Saint Vincent and the Grenadines 2003–2007；计数为 0 或缺失，均得到 1.0）。双零行不进入比值分布/配对统计，除非在明确的“含双零=1”敏感性中重纳入。

### 2.4 异常规则、样本标志与派生布尔量

| 字段 | 定义/规则 | 取值或计数 | 代码行 |
|---|---|---|---|
| `anomaly_rule` | 仅对 EX1–EX4 的 7 个国家-年按国家名+年份精确硬编码；其余为空串 | 7 行/5 国 | L186–191 |
| `excluded_anomaly` | `anomaly_rule != ''`；被排除行**保留原值**在 CSV | 7 / 5 国 | L191 |
| `analytic_panel` | `~excluded_anomaly` | 685 / 69 | L193 |
| `double_reported` | fatal `cov_code`==Reported 且 nonfatal `cov_code`==Reported；基础 692 中未排除 EX | 520 / 54（基础；与 `analytic_panel` 交集 = `main_double_reported` 513 / 52） | L162 |
| `coverage_pair` | 两结局 coverage 代码组合：Reported+Reported；Compensated+Compensated；Unspecified_both；Other_explicit（两者均以 Other 开头）；其余 Mixed | 分析面板 685：513 / 112 / 36 / 2 / 22 | L155–161 |
| `both_explicit_rep_or_comp` | 两结局 cov 均在 {Reported, Compensated} | — | L163 |
| `sens_explicit_repcomp` | `analytic_panel & both_explicit_rep_or_comp`（宽口径明示） | 629 / 60（配对 618 / 58） | L196 |
| `sens_all_coverage` | 等于 `analytic_panel`（不限 coverage） | 685 / 69（配对 671 / 67） | L197 |
| `sens_double_compensated` | analytic 且两结局均 Compensated | 112 / 16 | L198 |
| `main_double_reported` | `analytic_panel & double_reported`（主口径） | 513 / 52（配对 503 / 50） | L195 |
| `sens_incl_EX4` | `~anomaly_rule.str.startswith(('EX1','EX2','EX3'))`（仅保留 EX4 两行）；注意该标志含非 double-Reported 行 | 687 / 69；与 double_reported 同时为 515 / 52（配对 505 / 50） | L194 |
| `work_denominator_unreliable` | 非排除行且 `recon_status_fatal` 或 `recon_status_nonfatal` == severe_mismatch；不排除，仅提示 WORK 不能当该行分母 | 31 / 14 国 | L192 |
| `denom_same_explicit` | 两结局 denom 代码相等且不属于 {unspecified, other_explicit} | analytic 297 / 39；main 218 / 28；main paired 214 / 27 | L164 |
| `refgroup_same_explicit` | 两结局 refgroup 代码相等且 != 'unspecified'；**若两结局为同一 other_explicit 明示原文（如 Wage earners / blue collar / production workers）也满足**（main 中 3 行） | analytic 232 / 38；main 194 / 32；main paired 189 / 32 | L165 |

### 2.5 元数据原始列与代码列（每结局各一套，后缀 `_fatal` / `_nonfatal`）

| 组 | 列名 | 说明/允许值 | 代码行 |
|---|---|---|---|
| coverage 原文/代码 | `cov_raw_*`, `cov_code_*` | 原文保留；代码：`Reported`, `Compensated`, `Other_explicit_reported_restricted`, `Other_explicit_nonstandard`, `Other_explicit`, `Unspecified` | L27–34, L110–124, L143 |
| 率分母原文/代码 | `denom_raw_*`, `denom_code_*` | 原文保留；代码：`workers_employed`, `employees`, `insured_persons`, `full_time_equivalents`, `workers_exposed_to_risk`, `other_explicit`, `unspecified` | L39–47, L144 |
| 参考人群原文/代码 | `refgroup_raw_*`, `refgroup_code_*` | 原文保留；代码：`employees`, `insured_persons`, `wage_earners`（仅当原文恰为 wage earners）, `other_explicit:<原文>`, `unspecified` | L49–52, L145 |
| 来源标签/代码 | `source_*`, `source_code_*` | `src_code`：取 ~' - ' 前第一段（如 ADM-IR、ADM-LIR、ES、EC、OE、Other…）；仅描述，不进入模型 | L54–56, L120, L146 |
| 其他只保留原文、未编码的注记 | `typecases_raw_*`, `deathwin_raw_*`, `minabsence_raw_*`, `refperiod_raw_*` | 从 note_indicator / note_source 按条款名解析后原样保留；**未进入任何模型或筛选** | L109–124 |
| 注记存在指示 | `note_indicator_present_*`, `note_source_present_*` | 布尔，表示该结局注记字段是否非缺失 | L122–123 |
| 观测状态 | `obs_status_*` | 只从 RT 文件的 Male 行带入 `obs_status.label`。**在 692 行中两列全为 NaN**（RT 非致死文件无该列；RT 致死 Male 行在本面板均空）。原始文件中确有 15 行非空 obs_status（RT 致死 5 条 Unreliable；NB 致死 7 条 Unreliable；NB 非致死 3 条 Break in series），全部在 692 基础面板之外；task-37 保守剔除敏感性结果与主分析相同（变化 ≤2.3×10⁻¹⁴）。详见 `obs_status_resolution.md` | L121 |

### 2.6 率-计数-分母重算列

| 字段 | 含义/公式 | 代码行 |
|---|---|---|
| `rec_fatal_Male`, `rec_fatal_Female`, `rec_fatal_Total`, `rec_nonfatal_Male`, `rec_nonfatal_Female`, `rec_nonfatal_Total` | 重算率（每 10 万）= 案件数 / 参考人群千人 × 100（等价 NB/(WORK×1000)×100000） | L168–172 |
| `recon_ratio_fatal_Male` 等 6 个 | 重算率 / 官方已发布率 | L171–172 |
| `recon_status_fatal`, `recon_status_nonfatal` | 按男女两性比值判定的状态（判定顺序见 §5） | L173–182 |

## 3. 从原始注记文本到类别的编码规则（RECORD 7.1）

### 3.1 条款解析 `clause(s,key)`（L20–25）

- 对 `note_indicator.label` 与 `note_source.label` 按分隔符 `' | '` 切段，每段按 `': '` 拆为 `key: value`；返回键名精确等于指定 key（去首尾空白）的值，否则 None。
- 仅取 **Male 行** 的注记（L108–114）；拟合前用 `sex_note_check`（L129–139）核对同国家-年 Male 与 Female 行的注记逐字相同：`note_indicator.label` 有值对 fatal 650 对、nonfatal 654 对，差异 0；`note_source.label` 345 / 360 对，差异 0；`source.label` 692 / 692 对，差异 0。因此注记可作为国家-年属性。该核对是**内部字符串一致性检查**，不是外部效度验证。
- `_isblank(raw)`（L36–37）：None 或非字符串 NaN 视为空。

### 3.2 Coverage（`cov_code`，L27–34；按顺序优先匹配）

| 优先级 | 条件（字符串） | 编码 |
|---:|---|---|
| 1 | 空 / NaN | `Unspecified`（由调用处 L143 处理） |
| 2 | 原文 strip 后精确 == `Reported injuries` | `Reported` |
| 3 | 精确 == `Compensated injuries` | `Compensated` |
| 4 | `startswith('Reported injuries')`（其余以该串开头者，如 'Reported injuries, excluding…' 或 'Reported injuries in construction projects only'） | `Other_explicit_reported_restricted` |
| 5 | 包含子串 `'onstandard'`（原文 'Nonstandard coverage of occupational injuries'） | `Other_explicit_nonstandard` |
| 6 | 其他非空明示文本 | `Other_explicit` |

实测分布（基面板 692 → 全分析面板 685 → 主口径 513）：

| 结局 | 原始字符串（base 692） | 编码 | base | analytic | main |
|---|---|---|---:|---:|---:|
| fatal | Reported injuries | Reported | 527 | 520 | 513 |
| fatal | Compensated injuries | Compensated | 113 | 113 | 0 |
| fatal | NaN | Unspecified | 50 | 50 | 0 |
| fatal | Nonstandard coverage of occupational injuries | Other_explicit_nonstandard | 2 | 2 | 0 |
| nonfatal | Reported injuries | Reported | 529 | 522 | 513 |
| nonfatal | Compensated injuries | Compensated | 121 | 121 | 0 |
| nonfatal | NaN | Unspecified | 38 | 38 | 0 |
| nonfatal | Nonstandard coverage of occupational injuries | Other_explicit_nonstandard | 2 | 2 | 0 |
| nonfatal | Reported injuries in construction projects only | Other_explicit_reported_restricted | 2 | 2 | 0 |

（主口径要求两结局均 Reported，故 main 两列均为 513 Reported；主口径 513 行不含 7 个被排除的 Reported 行。）`coverage_pair` 优先级（L155–161）：Reported+Reported → Compensated+Compensated → Unspecified+Unspecified → 两者都以 'Other' 开头 → 其余 Mixed。分析面板 685 分布：Reported+Reported 513、Compensated+Compensated 112、Unspecified_both 36、Mixed 22、Other_explicit 2。

### 3.3 率分母 Type of rate（`denom_code`，L39–47）：先小写，按下列子串顺序

| 顺序 | 子串（小写后） | 编码 |
|---:|---|---|
| 1 | `workers employed` | `workers_employed` |
| 2 | `employees` | `employees` |
| 3 | `persons insured` | `insured_persons` |
| 4 | `full-time equivalents` | `full_time_equivalents` |
| 5 | `workers exposed to risk` | `workers_exposed_to_risk` |
| 6 | 其他非空明示文本 | `other_explicit` |
| — | 空 / NaN | `unspecified` |

原始字符串（仅出现在 death/其他结局对应的已观测值）：`Incidence rate (per 100'000 workers employed)`、`... employees`、`... persons insured`、`... full-time equivalents`、`... workers exposed to risk`。分布（base 692）：致死 NaN 373 / insured 108 / employees 100 / workers employed 92 / FTE 13 / exposed 6；非致死 NaN 378 / employees 110 / insured 103 / workers employed 81 / FTE 13 / exposed 7。分析面板 685 与主口径 513 的分布见 `counts_stage2.json → coding_distributions`（与稿件 Table 1B 一致）。实测未出现 `other_explicit`。

### 3.4 参考人群 Reference group coverage（`ref_code`，L49–52）：strip 后小写，精确字典匹配

| 原始字符串（精确） | 编码 |
|---|---|
| `Employees` | `employees` |
| `Insured persons` | `insured_persons` |
| `wage earners`（若出现） | `wage_earners` |
| 其他非空原文 | `other_explicit:` + 原始原文（保留） |
| 空 / NaN | `unspecified` |

实测原文与计数（base 692）：致死 NaN 448、Employees 123、Insured persons 114、`Nonstandard coverage of employed and/or unemployed persons` 4 → `other_explicit:Nonstandard coverage of employed and/or unemployed persons`、`Wage earners / blue collar / production workers` 3 → `other_explicit:Wage earners / blue collar / production workers`；非致死 NaN 441、Employees 123、Insured persons 121、同理 Nonstandard 4、Wage earners 3。分析面板 685 与主口径 513 分布见 `counts_stage2.json`。

### 3.5 其他字段

- `source_code`（`src_code` L54–56）：`source.label` 非空时按 `' - '` 取首段并 strip（如 `ADM-IR`, `ADM-LIR`, `ADM-REO`, `ADM-RWO`, `ES`, `EC`, `ADM`, `OE`, `Other`, `ADM-EOR`, `ADM-EBR`）；空 → `unspecified`。仅描述性保留。
- `typecases_raw_*`（键 `Type of cases of occupational injuries`）、`deathwin_raw_fatal`（键 `Time period for occurrence of death`）、`minabsence_raw_nonfatal`（键 `Minimum period of absence from work`）、`refperiod_raw_*`（键 `Data reference period`）：解析后仅保留原文，不编码、不筛选。
- **只编码明示项原则**（L382）：未写明一律 Unspecified/unspecified，不根据来源、年份、他国惯例或相邻年份推断；原文全部保留于 `*_raw`。Unspecified 不等于“无分母/相同口径”。

## 4. 基础联合面板的筛选流程（可执行，RECORD 6.1）

1. **读入** 五个指标 CSV + TOC + download_log（L59–65）；`file_meta` 核对行数/国家数与 TOC（L68–84）。
2. **取 Migrant Total 并宽化**（`wide_vals`，L87–93）：筛选 `classif1.label == 'Migrant status: Total'`；`pivot_table(index=['ref_area.label','time'], columns='sex.label', values='obs_value', aggfunc='first')`；保证 Total/Male/Female 三列存在，返回 `[ref_area.label, time, Total, Male, Female]`。分别对 RT 致死、RT 非致死调用。
3. **内连接两结局并保留四格齐全**（L95–99）：`wf.merge(wn, on=['ref_area.label','time'], how='inner')`；`dropna(subset=['Male_f','Female_f','Male_n','Female_n'])`；转数值并排序。断言 `len(j)==692`（L127）。→ **692 国家-年 / 70 国 / 1990–2025**（1990 为最小年，2025 最大；`verify_reproducibility.py` 复核）。`Migrant status` 的 Migrants/Non-migrants 分层因联合国家过少（17 / 23 国）未纳入，仅用 Total。
4. **附加 NB 案件数与 WORK 参考人群**（`attach`，L101–106）：三个宽表按 (国家,年) 左连接；列后缀 `_nbF` (致死案件数), `_nbN` (非致死案件数), `_wk` (WORK 千人)；非匹配为 NaN。
5. **附加注记与解析**（`note_tbl`，L109–126）：分别从 RT 致死/非致死的 Male 行解析覆盖、分母、案件类型、死亡窗、缺勤、参考人群、参考期、来源、obs_status、注记存在指示；左连接进 j。
6. **编码与派生标志**（L142–146、L154–165）。
7. **重算/异常/样本标志/零处理**（L168–223）。
8. **导出**（L317–328）：`analysis_dataset.csv`（692 × 89）；`analysis_main_panel.csv`（513 × 89）；`table_anomaly_rows.csv`；其余 5 张表与 `counts_stage2.json`。

### 样本流（实测，验证脚本全部复核）

| 阶段 | 规则/字段 | 国家-年 | 国家 |
|---|---|---:|---:|
| 基础联合面板 | RT 两文件，Migrant Total，同年同国四格率非缺失 | **692** | **70** |
| 排除 EX1–EX2 | `excluded_anomaly=True`（7 行 / 5 国；EX1 2, EX2 1, EX3 2, EX4 2） | −7（涉及 5 国；South Africa 整国退出） | −1（净） |
| 全部分析面板 | `analytic_panel=True` | **685** | **69** |
| 主口径 | `analytic_panel & cov_fatal==Reported & cov_nonfatal==Reported` → `main_double_reported` | **513** | **52** |
| 主配对（比值/配对比较/模型） | `main_double_reported` 且非 `both_zero_fatal`/`both_zero_nonfatal` 且两比值非缺失 → `paired_mask`（model.py L19–20） | **503** | **50** |

- 513 → 503 的 10 行全部为致死双零（主口径非致死双零 0 行、无其他缺失）。
- 2010–2025 主配对：298 / 47；≥3 年国家：38 国 / 485 国家-年；≥5 年：32 国 / 465 国家-年。
- 其他敏感性/口径样本：宽明示（`sens_explicit_repcomp`）629 / 60，配对 618 / 58；双 Compensated 112 / 16（配对 112/16）；全分析面板配对 671 / 67；保留 EX4 且 doubleReported 的配对 505 / 50（对应 515/52 行）；raw-positive-only 主配对 489 / 47。
- `analysis_main_panel.csv` 是 `main_double_reported=True` 的 513 行（含 10 双零），不是 503 行的 paired 子集；paired 掩码需另行应用（model.py L19–20）。

## 5. 率-计数-分母核对规则（RECORD 12.2）

- 重算公式（L168–172）：`rec = NB / WORK_thousands × 100`（即每 10 万人；WORK 单位千人）。
- `recon_ratio_{e}_{sex} = rec / published`（L171–172）。
- 状态判定顺序（`stat`，L173–182，对每个结局按男、女两性同时判定；Total 不参与状态判定）：
  1. 若 `Male_wk` 或 `Female_wk` 缺失或 ≤0 → `missing_work`；
  2. 否则若 `Male_{nb}` 或 `Female_{nb}` 缺失 → `missing_counts`；
  3. 取非缺失的 M/F 比值列表；若为空（例如官方率均为 0 无法相除）→ `undefined_pub_zero`；
  4. 若 M 与 F 比值均非缺失且 `|ratio−1| ≤ 0.005`（0.5% 容差）→ `exact`；
  5. 若任一方比值 `< 0.5` 或 `> 2`（重算/发布相差超过 2 倍）→ `severe_mismatch`；
  6. 其余可算者 → `minor_mismatch`。
- 实测全 692 行（`verify_reproducibility.py` 核对）：致死 exact 154、minor 361、severe 29、missing_work 118、missing_counts 25、undefined_pub_zero 5；非致死 exact 443、minor 98、severe 24、missing_work 118、missing_counts 9。两性同时 exact 的国家-年即 154（22.3%）/ 443（64.0%）。
- `work_denominator_unreliable`（L192）：非排除行且任一结局 `severe_mismatch` → **31 行 / 14 国**；这些行**保留**在 `analytic_panel` 与主分析中（官方率不变），仅提示 INJ_WORK 不是该行可用的分母，不应做计数/分母比分析。它们与“排除”的 7 行是两套不同处理：严重不一致只标 WORK 标志；要成为 EX 排除行必须能据率-计数-分母证据判定**已发布率本身异常**且列入下方固定规则。
- 主结局始终使用官方已发布率（RT），不以重算率替换，不插补。

## 6. 异常清洗规则 EX1–EX4：阈值、排除/保留逻辑（RECORD 12.2）

**重要实现事实**：`build_stage2.py` L186–190 并未实现一个对所有国家-年自动打分的通用异常检测器；它把经数据检查后确定的 7 个 (国名, 年份) 单元按精确条件硬编码为 `anomaly_rule`。用于识别的量化依据是：reconciliation 的 `exact` 容差 0.5% 与 `severe_mismatch` 阈值（任一方 ratio<0.5 或>2，即 >2 倍差异）+ 对时间序列/相邻年份/分母量级/男女性别方向/Total 与分性别之和一致性的回查。这些规则是数据检查后确定、**未预注册**（稿件 2.4、Limitations 已披露），根因未向 ILOSTAT 或国别来源确认（本包同样未做）。

| 规则（代码条件，L187–190） | 国家-年 | 判定依据（来自 `counts_stage2.json → anomaly_rules` 与 `数据准备与口径报告.md` §3） | 排除/保留逻辑 |
|---|---|---|---|
| **EX1** `Finland & year in {2009,2010}` | Finland 2009, 2010 | 发布率与 NB/WORK 重算逐位一致，但 WORK 总量约 21.2 千（邻近 2005–2007 约 2,098–2,178 千；2019 2,533 千），约小 100 倍，致率被放大约 100 倍；非致死率同理；NB 计数本身量级正常 | 排除出所有率分析（`excluded_anomaly=True`，`analytic_panel=False`），原值保留于 `analysis_dataset.csv` 与 `table_anomaly_rows.csv` |
| **EX2** `South Africa & year==2024` | South Africa 2024 | 发布致死率 M 116.076 / F 440.917 / T 556.992，而 NB/WORK 重算 M 1,008.62 / F 266.59 / T 733.40，男女方向反转且三值互不自洽；非致死率可重算但非致死案件 125,841 > 参考人群 106,763；发布率隐含的分性别分母彼此不等 | 整国家-年排除；South Africa 为联合面板唯一年份，故整国退出（`excluded_countries_entirely=["South Africa"]`） |
| **EX3** `El Salvador & year in {2009,2010}` | El Salvador 2009, 2010 | 两结局、两性、Total 发布率约为 NB/WORK 重算的 1/100（重算/发布约 91–102 倍）；WORK 规模与 2000–2003 同量级（约 68–70 万，非分母骤降）；若采信发布总致死率 0.15/0.14，则 102/96 例死亡需约 6,800 万工人，不合理 | 排除出所有率分析；原值保留 |
| **EX4** `(Czechia & year==2010) or (Slovakia & year==2008)` | Czechia 2010；Slovakia 2008 | 致死女性发布率 9.867 / 2.21，而由女性 NB 案件数/女性 WORK 重算为 0.530 / 0.214（发布/重算约 18.6 / 10.3 倍；重算/发布 0.054 / 0.097）；同年 Total 发布 2.807/4.20 与重算 2.807/4.202 精确一致，男性及两结局非致死均一致；Czechia 2010 为排除前唯一男致死率<女致死率的行 | 主口径/全分析面板排除两行；`sens_incl_EX4=True`（不属 EX1–EX3）用于保留敏感性（与 double_reported 交集 515/52；配对 505/50）；原值保留。报告注明其非致死单指标序列本身可用，但主分析标志按整行处理 |

- `excluded_anomaly` 7 行 / 5 国：Czechia 2010、El Salvador 2009–2010、Finland 2009–2010、Slovakia 2008、South Africa 2024（验证脚本逐行核对一致）。
- 保留：**所有 685 非排除行**（含 29 行致死 severe + 24 行非致死 severe 中不属于 EX 的 31 行 WORK 不可靠标志行；两者有重叠），以及 EX4 在敏感性中的 2 行。

## 7. 一般清洗/范围/缺失处理（RECORD 12.2，如实披露）

- **重复**：原始 5 文件按 `(ref_area, time, sex, classif1)` 重复键为 0；`analysis_dataset.csv` 按 `(country, year)` 重复为 0（本包只读实测）。但构建代码没有显式的 `drop_duplicates` / 重复断言；`pivot_table(aggfunc='first')` 若遇重复会取第一条。
- **数值范围/负值/单位检查**：`build_stage2.py` **没有**通用的范围界限、负值断言或单位一致性校验；仅依赖 ILOSTAT 标签值 + 重算一致性核对。只读实测 692 行 `rate_*` 最小 0、最大 323,952.21（即 EX1 Finland 非致死率），无负值；原始 5 文件 `obs_value` 无负值。未做缩尾/winsorize、截尾或插补。
- **obs_status 标志**：见 §2.5 与 `obs_status_resolution.md`。task-24 构建时 `obs_status_fatal` 只从 RT 致死率 Male 行带入（入样行全空），RT 非致死率文件无该列，原始 NB 文件的 obs_status 未并入——派生两列只反映进入面板的率文件行，不代表原始无标记。task-37 核实原始 5 文件共 15 行非空标记（New Zealand 女性致死计数 7、United Kingdom 女性致死率 5、Republic of Moldova 2011 非致死计数 3），0 行进入 692/513/503，保守剔除样本与主分析相同；未作为主分析排除条件不改变结果（文档化/数据管理限制，本包不改旧数据）。
- **缺失**：无数值插补；四格官方率任一缺失即不入基础面板（内连接后 dropna）；NB/WORK 缺失保持 NaN 仅用于核对；注记缺失→Unspecified/unspecified 并作为独立类别保留；`denom_same_explicit`/`refgroup_same_explicit` 只对明示且相同者为 TRUE，缺失/未明示不视为相同。
- **零值而计数缺失按 0 的适用条件**：仅限 `add_ratio`（L209–217）的零值校正分支：当该行官方率出现 0（`zero_pattern != 'none'`）且某性别 NB 计数 NaN 而该性别官方率 == 0 时，把该计数按 0（L213–214）；若阳性性别计数缺失 → 比值 NaN；阳性率 >0 的行完全不用该规则。校正为在**案件数**上加 0.5，不是在对性别标准化后的率上加 0.5（稿件 Limitations 已述其近似性）。
- **双零处理**：`ratio_*=1` 且标记 `both_zero_*=True`；所有比值汇总（`summ` L239–243：`d = df[(~both_zero) & ratio.notna()]`）与配对掩码（model.py L19–20）均剔除双零行；仅在命名敏感性中按 ratio=1 重纳入（H1 `main_incl_both_zero` 513/52、`raw_positive_only` 489/47；主分析 503/50）。
- **权重**：全部未加权，国家-年等权（country-year equal weight）；`counts_stage2.json → definitions`（L409）与 `limits_and_gaps`（L416）明确“未加权、不按人口/分母加权”；模型中的国家固定效应与 CR1 聚类仅处理相关结构/国家不随时间差异，不是加权，也不调整国家构成变化。唯一例外是审阅期外部重算的 year-weighted Pearson r（见 README §外部计算），不属于阶段2主分析脚本。

## 8. 统计方法：聚类、CI、bootstrap、权重（供核对）

- **描述统计**（`build_stage2.py` L239–243）：中位数、IQR（`np.percentile(x,25/75)` 线性插值）、几何均值 `exp(mean(log ratio))`；按国家-年等权；不按分母/人口加权。Wilcoxon 符号秩（`scipy.stats.wilcoxon(diff, alternative='two-sided')`）与 Spearman（`scipy.stats.spearmanr`）基于国家-年独立假设，**未做聚类校正**，仅描述性，不作推断（L302–304；稿件 2.5 明确）。
- **H1 配对致死 vs 非致死**（`model.py` L19–20、L129–136）：主配对 503 / 50；\(d_i = \ln(\text{ratio\_fatal}_i)-\ln(\text{ratio\_nonfatal}_i)\)；\(\hat\beta=\overline d\)；用 `statsmodels` OLS（因变量 d，仅常数项）拟合 `cov_type='cluster', cov_kwds={'groups': country, 'use_correction': True}` 得 **CR1 国家聚类稳健 SE**；t 推断自由度 **G−1**（G 为国家数，主分析 49）；95% CI = \(\hat\beta \pm t_{0.975,G-1}\,SE\)；几何均值 RoR = \(\exp(\hat\beta)\)，CI 取指数。主估计：log 均值 1.7084、SE 0.0785、RoR 5.520（95% CI 4.714–6.464），491/503 RoR>1。同时报告国家等权均值（各国内先平均再跨国平均）及国家层 t/Wilcoxon（描述性）。
- **长表堆叠**（`make_long`，L22–41）：每个国家-年两行（`fatal=1/0`，`y=ln(sex ratio)`，`year_c=year−2010`，`cid` 国家编码）；行级 coverage 指标 `cov_rep`, `cov_comp`, `comp_row` 由该行结局对应的 `cov_code_fatal/nonfatal` 生成。
- **Model A**（L152–185）：A1 `y ~ fatal + year_c + C(cid)`；A2 `y ~ fatal + year_c + fatal:year_c + C(cid)`；A3 `y ~ fatal + C(cid) + C(year)`。`fit_sm`（L101–112）：`smf.ols(...).fit(cov_type='cluster', cov_kwds={'groups': country, 'use_correction': True})`，CR1；t 与 CI 使用 `t(G−1)`（`tstat` L43–48）；线性组合用参数协方差二次型（`lincomb` L50–54）；A2 的 `year_c` 系数 = 非致死年变化，`fatal:year_c` = 差值年变化，`year_c + fatal:year_c` = 致死年变化。
- **Model B**（L194–241）：B1 合并 `main_p`（double-Reported，comp_grp=0）与 `comp_p`（double-Compensated，comp_grp=1）→ 615 国家-年/58 国/1,230 行，公式 `y ~ fatal + comp_grp + year_c + fatal:year_c + fatal:comp_grp + C(cid)`；B2 在 `repcomp_p`（宽明示配对，618/58，1,236 行）用行级 `comp_row`（该行 cov==Compensated）公式 `y ~ fatal + comp_row + year_c + fatal:year_c + fatal:comp_row + C(cid)`（Compensated 行 227）；B3 在 `an_p`（671/67，1,342 行）行级 `cov_rep`, `cov_comp` 对“其他/未明示”基线：`y ~ fatal + cov_rep + cov_comp + year_c + fatal:year_c + fatal:cov_rep + fatal:cov_comp + C(cid)`。交互相关系数解释为 Compensated 组相对 Reported 组的“致死-非致死差距”对数比。
- **bootstrap**（L56–99、L72–99；L250–259）：**国家整群 pairs bootstrap**：以国家为重抽样单位，有放回抽 G 个国家（`rng.integers(0,G,G)`），复制被抽中国家的全部行作为一套聚类；在“国家内去均值（within）”吸收国家固定效应后用 OLS 估计、并计算 CR1 SE（`within_cr1`：c=(G/(G−1))·((N−1)/(N−K))，K=G+k；`np.linalg.pinv`）；要求 **B=499 个有效重抽样**（有限且关键项 SE>1e-10；最多尝试 3B 次）；bootstrap-t 95% CI：\(\hat\beta - q_{.975}(t_b)\cdot \widehat{SE}\) 到 \(\hat\beta - q_{.025}(t_b)\cdot \widehat{SE}\)，其中 \(t_b=(\beta_b-\hat\beta)/SE_b\)；双侧 bootstrap p = \(P(|t_b|\ge|\hat t|)\)；另报 percentile CI。种子 `SEED=20261218`；model.py 四个 bootstrap 种子 SEED+1..+4；min-years 网格 `SEED+20+k`（k=3,5）。实测四个主 bootstrap 均 499 有效；`_model_log.txt` 记 “bootstrap done in 2.0 s”。A1/A2/B1/B2 的 `within_cr1` 与 statsmodels 点估计/SE 的一致性写在 A 的 `_verify_within_vs_statsmodels_max_abs_beta_diff`（约 1.1e-14）。
- **稳健性补充**（`稳健性补充.py`）：同明示分母/参考组/交集 H1 子集（`h1` L19–29 与 model.py 同构，CR1 + t(G−1)）；按分母类别；同分母 raw-positive-only；留一国家 jackknife（50 次；H1 几何均值 RoR 5.379–5.726；A2 交互 jackknife）；≥3 年 / ≥5 年国家（A1、A2 及 A2 交互 bootstrap）；近似事后 **MDE**（L142–148）：\(\text{MDE}_{\log}=[t_{0.975,df}+t_{0.80,df}]\times SE\)，alpha=0.05 双侧、80% 功效，反变换为 exp(beta) 因子（B1 1.64、B2 1.63、B3 1.62，见稿件 3.4）。
- **H3 国家异质性**（model.py L262–272）：按国家求几何均值；国家均值对数致死率 vs 对数非致死率的 Pearson，国家均值比值的 Spearman；对数性别比对 50 个国家虚拟变量 OLS 的未调整 in-sample R²（0.368 / 0.631 / 0.510）；region/收入未编码、未做外部区域映射。v0.2 新增的 adjusted R²、Fisher z CI、year-weighted r 等属任务29审阅重算（见 README §外部计算）。

## 9. 验证状态：哪些做了、哪些没有做（RECORD 6.2）

**做过的内部核对**：
- TOC 行数/国家数 5/5 一致（`build_stage2.py` L68–84；本包复核）。
- 男女注记字符串一致的内部核对（L129–139）：6 个字段差异均为 0（n_pairs 见 §3.1）。
- 率-计数-分母重算与状态分类（§5）；EX1–EX4 的数值证据与逐行表（`table_anomaly_rows.csv`、`counts_stage2.json → anomaly_rules/anomaly_rows/anomaly_extra_evidence`）。
- 同行/模型内部一致性：`model.py` 的 within_cr1 与 statsmodels 系数/SE 近似相等（差异约 1e-14）；`make_figures.py` 对主样本 n=503、国家=50、RoR>1=491 等断言（L98–103）。
- task-37 obs_status 敏感性：原始 5 文件 15 行非空标记全部在 692 基础联合面板之外（0/692、0/513、0/503），保守剔除集合为空，H1/A1/A2 与主分析差值 ≤2.3×10⁻¹⁴；本包 verify 复核该结论。
- 本包只读复核：`verify_reproducibility.py` 的全部检查（哈希、原始文件行数/国家数/重复、样本计数、编码交叉表、公式、模型 JSON 关键值、图尺寸；见 `verification_log.md`）。

**未做（不得声称做过）**：
1. **未做编码词典或异常筛查算法的独立效度验证**：无第二独立编码者、无双人双编码、无编码者间一致率/Cohen's κ、无分歧仲裁记录；未与 ILOSTAT 官方分类/外部专家编码交叉核对；未引用或开展针对该编码/筛选算法的验证研究。编码由单一流程按公开注记文本实现（`build_stage2.py` L27–56、L142–146）。
2. **未向 ILOSTAT 或国家来源核实 EX1–EX4 根因**；EX 规则在数据检查后确定，未预注册。
3. **未做外部分母核验**：未下载就业/劳动力总量（EMP/World Bank 等）交叉验证 INJ_WORK；WORK 缺失 118/692、重算覆盖局限已报告。
4. **未做** 区域/收入分组、时变协变量调整、多重比较校正、个体层推断；未做 SDG 替代序列比对；未展开 Migrants/Non-migrants 联合面板。
5. 没有通用自动化的重复/范围/单位异常门禁；obs_status 标志未并入 analysis_dataset 的 NB/率全列，但 task-37 核实 15 个原始标记行全部在 692 之外、剔除敏感性估计变化 ≤2.3×10⁻¹⁴（§7、`obs_status_resolution.md`）。本包只读核对了重复与取值范围，未改动构建逻辑。

## 10. 快速行号索引（build_stage2.py）

| 函数/块 | 行号 |
|---|---|
| `sha256`, `clause` | 14–25 |
| `cov_code`, `_isblank`, `denom_code`, `ref_code`, `src_code` | 27–56 |
| 读入 5 文件 + TOC + download_log | 59–65 |
| 文件元数据与 TOC 核对 | 68–84 |
| `wide_vals` | 87–93 |
| RT 两结局内连接/dropna/断言 692 | 95–99, 127 |
| `attach` NB/WORK | 101–106 |
| `note_tbl` 注记解析 | 109–126 |
| 男女注记一致性 `sex_note_check` | 129–139 |
| 编码与 coverage_pair、派生标志 | 142–165 |
| 重算与 `recon_status` | 168–183 |
| 异常规则 EX1–EX4 与样本标志 | 186–198 |
| `add_ratio` 零值处理、比值、对数 | 201–223 |
| 描述性汇总表与配对描述统计 | 236–315 |
| 导出 `analysis_dataset.csv` / `analysis_main_panel.csv` / `table_anomaly_rows.csv` | 317–328 |
| `counts_stage2.json` 计数/编码模式/局限说明 | 380–419 |

（`model.py`：`paired_mask` 19–20；`make_long` 22–41；`tstat` 43–48；`lincomb` 50–54；`within_cr1` 56–70；`bootstrap_t` 72–99；`fit_sm` 101–112；H1 129–145；Model A 152–184；Model B 194–241；bootstrap 250–259；H3 262–272；写出 296–303。`稳健性补充.py`：`h1` 19–29；`within_cr1` 31–43；`fit_A` 51–58；`boot_interaction` 60–71；同明示分母/参考组 83–103；留一国家 108–129；min-years 131–137；MDE 142–150；额外核对 155–160。`make_figures.py`：读入 68–79；输入哈希 82–95；主样本掩码与断言 98–103；`save_fig` 106–121；`run_all` 902–921。）
