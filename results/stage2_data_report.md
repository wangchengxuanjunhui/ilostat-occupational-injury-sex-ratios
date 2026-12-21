# ILOSTAT 阶段2数据准备与口径报告

- 日期：2026-12-18（Asia/Shanghai）｜任务：task-24｜执行：ilostat-stage2
- 写域：`论文流水线/阶段2-ILOSTAT/`｜状态：已完成阶段2数据准备（描述性初表，未投稿、未联系作者）
- 上游：`论文流水线/阶段1-ILOSTAT/2026-12-18-ILOSTAT性别差距-可行性与查新简报.md`、`ilostat_feasibility_counts.json`
- 下游产物：`analysis_dataset.csv`（全量编码联合面板，692 行 × 89 列，含口径与标志位）、`analysis_main_panel.csv`（主口径子集，513 行）、`counts_stage2.json`（全部计数与统计量）、6 张补充统计表、下载与构建脚本

## 摘要

1. **新下载 3 个官方文件**（ILOSTAT R API，2026-12-18 09:27–09:40，HTTP 200）：`INJ_FATL_SEX_MIG_NB_A`（9,176 行/153 国）、`INJ_NFTL_SEX_MIG_NB_A`（10,095 行/152 国）、`INJ_WORK_SEX_MIG_NB_A`（4,867 行/121 国）；行数、国家数与 ILOSTAT TOC 的 `n.records`、`n.ref_area` 逐项一致（与阶段1缓存的两份率文件一并复核，5/5 一致）。
2. **计数—分母重算只能用于部分行**：`INJ_WORK_SEX_MIG_NB_A` 并非所有已发布率（`INJ_*_RT_A`）的严格分母。692 个国家—年中，男女两性均可在 0.5% 容差内由 `NB 案件数 / WORK 参考人群人数` 复算的仅 **154 行（致死率）**、**443 行（非致死率）**；致死率还缺 WORK 118 行、缺 NB 计数 25 行。故主结局沿用官方已发布率，重算仅用于异常回查与分母可用性标记。
3. **异常回查由阶段1 的 3 个国家—年扩大到 7 个（EX1–EX4）**：除 Finland 2009–2010、South Africa 2024 外，新发现 **El Salvador 2009–2010** 两指标率约被压小 100 倍、**Czechia 2010 与 Slovakia 2008** 致死女性率与案件数/分母相差约 10–19 倍（而官方 Total 与重算一致，疑为女性死亡数或率计算错误；Czechia 2010 是分析前唯一男性致死率低于女性的行）。7 行均标记 `excluded_anomaly=TRUE` 并保留原始值。
4. **分析面板**（`Migrant status: Total`；同年同国男、女率均非缺失；排除 EX1–EX4）：基础联合面板 692 国家年/70 国（1990–2025）→ **全部分析面板（有效口径不限 coverage）685 国家年/69 国**；**主口径（致死与非致死均为 Reported injuries）513 国家年/52 国**（2010–2025：299/48）；较宽敏感性（两指标均为明示 Reported 或 Compensated，任意组合）**629/60**（2010–2025：337/54）；双 Compensated 112/16 仅作描述（不足 20 国）。
5. **描述性性别比（男率/女率）初表**：主口径下，致死率性别比中位 **13.03**（IQR 9.17–19.67；n=503，其中 14 行为女性零值经计数 Haldane–Anscombe 校正，10 行双零剔除），非致死率性别比中位 **2.40**（IQR 1.75–3.05；n=513），非致死率有 18 行（3.5%）男率低于女率；致死率无一例男低于女。同一国家—年内，503 对配对中 97.6% 致死性别比高于非致死性别比，比值比（RoR）中位 **5.65**（IQR 3.69–8.62），Spearman ρ=0.291（p=2.8e-11）。以上均为未加权描述统计。

## 一、数据下载与文件级核验

### 1.1 新下载（本阶段写入 `raw/`；下载日志 `download_log.json`）

接口形如 `https://rplumber.ilo.org/data/indicator/?id=<ID>&type=label&format=.csv`，匿名 GET，返回 `application/octet-stream`。

| 指标 ID（ILOSTAT 题名） | URL | 下载时间（+08:00） | HTTP | 字节 | SHA256 |
|---|---|---|---:|---:|---|
| INJ_FATL_SEX_MIG_NB_A — Cases of fatal occupational injury by sex and migrant status | https://rplumber.ilo.org/data/indicator/?id=INJ_FATL_SEX_MIG_NB_A&type=label&format=.csv | 2026-12-18 09:27:30–09:27:33 | 200 | 2,632,815 | `87d29aeaf854be3d834106cb4242a276edcd27f2a312a02162651d2fe93a85be` |
| INJ_NFTL_SEX_MIG_NB_A — Cases of non-fatal occupational injury by sex and migrant status | https://rplumber.ilo.org/data/indicator/?id=INJ_NFTL_SEX_MIG_NB_A&type=label&format=.csv | 2026-12-18 09:27:34–09:27:37 | 200 | 3,004,896 | `135427ee1ba7496ffca1b699b045e87ef38229681ec06bcc2c495aa22d010301` |
| INJ_WORK_SEX_MIG_NB_A — Workers in the reference group by sex and migrant status (thousands) | https://rplumber.ilo.org/data/indicator/?id=INJ_WORK_SEX_MIG_NB_A&type=label&format=.csv | 2026-12-18 09:27:38–09:27:40 | 200 | 1,498,352 | `dd0fe43a35a8878e605cbc6f64a73609b4f023c7ee0479e22edfb40450b588ae` |

下载脚本：`download_ilostat.py`；原始件保存在 `raw/<ID>.csv`。

### 1.2 读取的阶段1缓存率文件（只读，未改动缓存；本阶段重算 SHA256 与行数）

| 指标 ID | 本地缓存路径 | 字节 | SHA256 |
|---|---|---:|---|
| INJ_FATL_SEX_MIG_RT_A — Fatal occupational injuries per 100'000 workers by sex and migrant status | `_src/cluster/paper-radar/_cache/INJ_FATL_SEX_MIG_RT_A.csv` | 1,664,991 | `def510977e7ae6432161c9b7a6a2f8285bc4057fcb539f0d1bee5cd7d850d6c0` |
| INJ_NFTL_SEX_MIG_RT_A — Non-fatal occupational injuries per 100'000 workers by sex and migrant status | `_src/cluster/paper-radar/_cache/INJ_NFTL_SEX_MIG_RT_A.csv` | 1,674,364 | `20cd391ae0d0f892c9cb76938f97914cfe3d9cda54ac994f93ce51b1e66465e3` |

### 1.3 文件级核验（实测）

| 指标 | 行数 | 国家数 | 年份 | 缺失 | 零值 | obs_status（全文件） | TOC 行数/国家数一致 |
|---|---:|---:|---|---:|---:|---|---|
| INJ_FATL_SEX_MIG_NB_A | 9,176 | 153 | 1970–2025 | 7 | 239 | Unreliable 7；其余空 | 9,176 / 153 ✓ |
| INJ_NFTL_SEX_MIG_NB_A | 10,095 | 152 | 1970–2025 | 0 | 25 | Break in series 3；其余空 | 10,095 / 152 ✓ |
| INJ_WORK_SEX_MIG_NB_A | 4,867 | 121 | 1970–2025 | 0 | 6 | 无该列 | 4,867 / 121 ✓ |
| INJ_FATL_SEX_MIG_RT_A | 5,033 | 131 | 1969–2025 | 5 | 201 | Unreliable 5；其余空 | 5,033 / 131 ✓ |
| INJ_NFTL_SEX_MIG_RT_A | 4,932 | 126 | 1970–2025 | 0 | 29 | 无该列 | 4,932 / 126 ✓ |

- 所有指标均无重复的 `(ref_area, time, sex, classif1)` 率值/计数行；`classif1` 取值为 Migrant status: Total / Migrants / Non migrants（致死 NB 另有 Unknown 283 行；WORK 另有 Unknown、EU Migrants、Migrants excluding EU 少量行）。本分析只用 `Migrant status: Total`。
- **性别注释一致性**：在 692 个联合国家—年中，致死 `note_indicator` 有值的 650 对、`note_source` 有值的 345 对，非致死 654/360 对，`source.label` 692/692 对；男、女两行的注释与来源字符串**差异均为 0**。因此 coverage/分母/参考人群可作为国家—年层级变量，与性别无关。

## 二、计数与分母核验（重算规则与结果）

### 2.1 重算定义

ILOSTAT 的 `INJ_WORK_SEX_MIG_NB_A` 单位为千人；对同一国家—年、同一移民身份（Total）、同一性别：

`recomputed_rate_per_100000 = NB_cases / (WORK_thousands × 1000) × 100000 = NB_cases / WORK_thousands × 100`

与官方已发布率 `RT` 比较 `ratio = recomputed / published`。判定：`exact` = 男女两性 |ratio−1| ≤ 0.005；`severe_mismatch` = 任一非缺失性别 ratio < 0.5 或 > 2；其余可算差异为 `minor_mismatch`；`missing_work` / `missing_counts`；官方率为 0 且无法计算者为 `undefined_pub_zero`。

### 2.2 全联合面板（692 国家年）重算结果

| 结局 | 性别 | 可算行 | 精确复算（≤0.5%） | 不一致（>0.5%） | 缺 NB 计数 | 缺 WORK | 官方零值 |
|---|---|---:|---:|---:|---:|---:|---:|
| 致死 | Male | 555 | 391 | 164 | 30 | 118 | 13 |
| 致死 | Female | 535 | 167 | 368 | 46 | 118 | 35 |
| 致死 | Total | 563 | 362 | 201 | 26 | 110 | 13 |
| 非致死 | Male | 565 | 457 | 108 | 23 | 118 | 1 |
| 非致死 | Female | 565 | 464 | 101 | 23 | 118 | 1 |
| 非致死 | Total | 574 | 463 | 111 | 18 | 110 | 1 |

按国家—年、男女两性同时判定（加权后）：

| 结局 | 两性均 exact | minor_mismatch | severe_mismatch | 缺 WORK | 缺 NB 计数 | 官方零值无法算 | 合计 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 致死 | **154** | 361 | 29 | 118 | 25 | 5 | 692 |
| 非致死 | **443** | 98 | 24 | 118 | 9 | 0 | 692 |

**判读**：

- 非致死率约 64.0% 的国家—年可由 NB/WORK 精确复算；致死率仅 22.3%。分性别看，致死女性率仅 167/535（31%）精确，男性 391/555（70%）——说明 WORK 中“参考人群人数”与已发布率所用分母/覆盖范围在相当多国家并不相同（例如 WORK 注释的 coverage 与 NB/RT 注释不一致，或只覆盖受保雇员、某类计划），**不能把 INJ_WORK 当作所有 RT 率的统一分母**。
- 不一致程度分布很宽：许多是 0.5%–几% 的舍入/覆盖差异，少数达 10–1000 倍（见第三节）；因此本阶段删除的只是能明确判定为率异常的行，其余不一致行保留官方率并在数据集中以 `recon_status_fatal/nonfatal`、`work_denominator_unreliable` 显式标记。`work_denominator_unreliable=TRUE` 共 **31 行**（非排除行中重算差异超 2 倍者；含 Cyprus 2021–2025、France 2018–2022 等），这些行在进行任何“计数/分母比”分析时应剔除或做敏感性，而不应进入性别比率的分子/分母改造。

## 三、异常值回查与处理规则

回查材料：官方 RT 率、官方 NB 案件数、官方 WORK 参考人群人数、注释字段；重算 `rec = NB/WORK×10^5`（千人为单位时 `NB/WORK_thousands×100`）。所有被排除行在 `analysis_dataset.csv` 中保留原值，`anomaly_rule` 记录规则、`excluded_anomaly=TRUE`。

### 3.1 排除规则汇总

| 规则 | 国家—年 | 官方发布值（Rate per 100,000） | NB 案件数（M/F/Total） | WORK 参考人群（千人，M/F/Total） | 重算值（M/F/Total） | 重算/发布（M/F/Total） | 处理 |
|---|---|---|---|---|---|---|---|
| **EX1** 率被 WORK 分母缩小约 100 倍而放大 | Finland 2009 | 致死 272.08 / 36.57 / 150.74；非致死 313,992.81 / 127,932.71 / 218,131.71 | 致死 28/4/32；非致死 32,313/13,992/46,305 | 10.291 / 10.937 / 21.228 | 同左列发布值（272.08/36.57/150.74；313,992.81/127,932.71/218,131.71） | 1.000 / 1.000 / 1.000（两指标均 exact） | 剔除该国家—年（全率分析） |
| **EX1** | Finland 2010 | 致死 269.78 / 36.98 / 150.96；非致死 323,952.21 / 135,339.25 / 227,692.60 | 致死 28/4/32；非致死 33,623/14,641/48,264 | 10.379 / 10.818 / 21.197 | 同发布值 | 1.000 / 1.000 / 1.000（两指标 exact） | 同上 |
| **EX2** 发布致死率与案件/分母不可调和且性别方向反转 | South Africa 2024 | 致死 116.076 / 440.917 / 556.992；非致死 114,197 / 122,936 / 117,869 | 致死 672/107/783；非致死 76,085/49,343/125,841 | 66.626 / 40.137 / 106.763 | 致死 **1,008.62 / 266.59 / 733.40**；非致死与发布一致 | 致死 8.69 / 0.605 / 1.317；非致死 1.000 / 1.000 / 1.000 | 剔除该国家—年（唯一联合年，故该国退出面板） |
| **EX3** 两指标发布率约被压小 100 倍 | El Salvador 2009 | 致死 0.220 / 0.050 / 0.150；非致死 40.83 / 15.18 / 30.09 | 致死 89/13/102；非致死 16,169/4,333/20,502 | 396.051 / 285.399 / 681.450 | 致死 22.47 / 4.56 / 14.97；非致死 4,082.6 / 1,518.3 / 3,008.6 | 致死 102.1 / 91.1 / 99.8；非致死 100.0 / 100.0 / 100.0 | 剔除该国家—年 |
| **EX3** | El Salvador 2010 | 致死 0.220 / 0.030 / 0.140；非致死 37.95 / 15.81 / 28.68 | 致死 88/8/96；非致死 15,347/4,605/19,952 | 404.424 / 291.325 / 695.749 | 致死 21.76 / 2.75 / 13.80；非致死 3,795.0 / 1,581.0 / 2,867.7 | 致死 98.9 / 91.5 / 98.6；非致死 100.0 / 100.0 / 100.0 | 剔除该国家—年 |
| **EX4** 致死女性率与案件数/分母相差 10–19 倍；官方 Total 与重算完全一致 | Czechia 2010 | 致死 5.013 / 9.867 / 2.807 | 致死 110/11/121 | 2,234.124 / 2,076.836 / 4,310.960 | 致死 **4.92 / 0.530 / 2.807** | 致死 0.982 / **0.054** / 1.000 | 剔除该国家—年 |
| **EX4** | Slovakia 2008 | 致死 8.00 / 2.21 / 4.20 | 致死 78/2/80 | 968.162 / 935.705 / 1,903.867 | 致死 **8.06 / 0.214 / 4.202** | 致死 1.007 / **0.097** / 1.000 | 剔除该国家—年 |

注：EX3 的 2010 年非致死重算 Total 28.68×99.99%≈28.68（发布 28.68）；上表重算值 2,867.7 为按 ratio 99.99% 推算，精确分子/分母可由脚本复算。El Salvador 2009 重算非致死按 30.09×100=3,009；报告正文用“约 3,000”表述。

### 3.2 逐条证据

- **EX1（Finland 2009–2010）**：官方致死/非致死率与 NB/WORK 重算逐位吻合（如 2009 致死男 28/10.291 千×100=272.08；非致死男 32,313/10.291×100=313,992.81），所以率不是算术错误而是**分母本身异常**：WORK 2009 总参考人群 21.228 千、2010 21.197 千，而 2007 为 2,178.1 千、2018 为 2,507.0 千、2019 为 2,533.0 千、2024 为 2,602.0 千；且 2011–2017 无 WORK 值。即 2009–2010 偏小约 100 倍，导致率放大约 100 倍（另见 `anomaly_extra_evidence.Finland_work_ref_total_all_available_years_2000_2024`）。处理：排除两行；其 NB 案件数本身量级正常，但仍不用于率。
- **EX2（South Africa 2024）**：发布致死率男 116.076、女 440.917、Total 556.992；由 NB/WORK 重算应为男 1,008.62、女 266.59、Total 733.40——男女方向由“女>男”反转为“男>女”，且三值互不自洽（发布率隐含的分母：男 578,931、女 24,268、Total 140,577 人，彼此不等，也不等于 WORK 的 66,626 / 40,137 / 106,763 人）。非致死率与 NB/WORK 完全一致，但参考人群仅 106,763 人而非致死案件 125,841 起，案件数为参考人群的 117.9%，作为全国率的分母明显不完整/口径不匹配。处理：整国家—年剔除；South Africa 是联合面板中该国唯一年份，故退出分析。
- **EX3（El Salvador 2009–2010）**：两指标、两性、Total 的发布率均为 NB/WORK 重算值的约 1/100（重算/发布约 91–102）；WORK 总量约 68–70 万人，与前几年（2000–2003 571–581 千）同一量级，并无骤降。若采信发布 Total 致死率 0.15/0.14（每 10 万），则 102/96 例死亡需要约 6,800 万工人，超过该国人口，不合理。发布率量级与计数矛盾，判定为率尺度异常（约小 100 倍）。处理：剔除两行。
- **EX4（Czechia 2010、Slovakia 2008）**：两国当年致死 Total 的发布值与 NB Total/WORK Total 重算值精确一致（Czechia 2.807 vs 121/4,310.96 千×100=2.807；Slovakia 4.20 vs 80/1,903.867 千×100=4.202），男性率也一致到 1% 内，非致死率均精确；唯独致死女性率不可能由女性案件数/女性 WORK 分母得到：Czechia 11/2,076.836 千×100=0.530，发布 9.867（发布/重算≈18.6 倍）；Slovakia 2/935.705 千×100=0.214，发布 2.21（≈10.3 倍）。且 Czechia 2010 是排除前全分析面板中唯一男性致死率<女性率的行（5.013 vs 9.867），若保留会把唯一的“倒挂”极值带入结果，故必须剔除并记录。处理：剔除两国家—年（其非致死序列单指标仍可用）；`sens_incl_EX4` 保留两行做敏感性，主口径与全部分析面板均不含它们。

### 3.3 WORK 侧不可靠但不改变官方率的行

以下行不是官方率被排除，而是 `INJ_WORK` 数值与官方率相差超过 2 倍，标记 `work_denominator_unreliable=TRUE`（31 行，14 国）：Australia 1997–1998；Austria 2008、2016、2021；Belarus 2009–2010、2023；Cyprus 2021–2025；El Salvador 2000；France 2018–2022、2024；Hungary 2022–2025；Jamaica 2025；Kazakhstan 2017；Latvia 2021；Luxembourg 2021；Monaco 2025；Myanmar 2007；Romania 2022。典型为 Cyprus 2021–2025（重算/发布约 530–1,000 倍；WORK 总量仅 0.39–0.46 千，而 2002 为 242.87 千）与 France 2018–2022（约 6–37 倍；WORK 2018 年为 1,246.2 千，而 1996 年 14,473.8 千）。这些行官方率数值本身仍与案件数×合理就业分母相容，但 WORK 明显不是其分母，不能用于计数/分母复算；主结局使用官方率时保留并在数据集中带标志。

## 四、报告口径编码表（仅明示项编码，不推断）

编码对象为每个国家—年的 `note_indicator.label` 与 `note_source.label`（男女一致已验证）。**未写明一律 `Unspecified/unspecified`，不根据来源、年份或他国惯例推断**；原始文本保留在 `*_raw` 列。

| 变量 | 原始条款（文件） | 代码映射 | 分析面板（685 行）分布 | 主口径（513 行）分布 |
|---|---|---|---|---|
| coverage_fatal（致死覆盖率） | note_indicator → `Coverage of occupational injuries`（RT 致死文件） | `Reported injuries`→Reported；`Compensated injuries`→Compensated；`Nonstandard coverage of occupational injuries`→Other_explicit_nonstandard；缺失→Unspecified | Reported 520；Compensated 113；Unspecified 50；Other_explicit_nonstandard 2 | Reported 513 |
| coverage_nonfatal（非致死覆盖率） | 同上（RT 非致死文件） | 同上；`Reported injuries, excluding those with less than four days...` 与 `Reported injuries in construction projects only`→Other_explicit_reported_restricted；缺失→Unspecified | Reported 522；Compensated 121；Unspecified 38；Other_explicit_nonstandard 2；Other_explicit_reported_restricted 2 | Reported 513 |
| coverage_pair（两指标覆盖率组合） | 派生 | Reported+Reported；Compensated+Compensated；Mixed（任何不一致组合）；Unspecified_both；Other_explicit | Reported+Reported 513（52 国）；Comp+Comp 112（16）；Mixed 22（11）；Unspecified_both 36（11）；Other_explicit 2（2） | Reported+Reported 513（52） |
| denom_fatal / denom_nonfatal（率分母，仅明示 Type of rate） | note_indicator → `Type of rate` | workers employed→`workers_employed`；employees→`employees`；persons insured→`insured_persons`；full-time equivalents→`full_time_equivalents`；workers exposed to risk→`workers_exposed_to_risk`；缺失→unspecified | 致死：unspecified 370；insured_persons 104；employees 100；workers_employed 92；full_time_equivalents 13；workers_exposed_to_risk 6。非致死：unspecified 374；employees 110；insured_persons 100；workers_employed 81；full_time_equivalents 13；workers_exposed_to_risk 7 | 致死 unspecified 284；insured 78；workers_employed 69；employees 66；FTE 10；exposed 6。非致死 unspecified 292；insured 74；employees 68；workers_employed 63；FTE 9；exposed 7 |
| refgroup_fatal / refgroup_nonfatal（参考人群，仅明示） | note_source → `Reference group coverage` | Employees→employees；Insured persons→insured_persons；Wage earners / blue collar / production workers 与 Nonstandard coverage of employed and/or unemployed persons→other_explicit（保留原文）；缺失→unspecified | 致死：unspecified 444；employees 123；insured_persons 111；other_explicit 7。非致死：unspecified 437；employees 123；insured_persons 118；other_explicit 7 | 致死 unspecified 319；employees 99；insured 92；other_explicit 3。非致死 unspecified 311；employees 104；insured 95；other_explicit 3 |
| denom_same_explicit（两指标分母明示且相同） | 派生 | 两指标 denom 均非 unspecified 且代码相等 | 297 行 / 39 国 | 218 行 / 28 国 |
| refgroup_same_explicit（两指标参考人群明示且相同） | 派生 | 两指标 refgroup 均非 unspecified 且代码相等 | 232 行 / 38 国 | 194 行 / 32 国 |

其他保留的原始口径列（未纳入主编码，可作后续敏感性）：`typecases_raw_*`（Type of cases）、`deathwin_raw_fatal`（Time period for occurrence of death）、`minabsence_raw_nonfatal`（Minimum period of absence）、`refperiod_raw_*`（Data reference period）、`source_*`、`obs_status_*`、`note_*_present_*`。分析面板 `note_indicator` 仍缺失致死 42/685、非致死 38/685；`note_source` 缺失致死 346、非致死 330；主口径因要求两边均 Reported，`note_indicator` 无缺失，但 `note_source` 仍缺致死 249、非致死 236（所以参考人群明示者只是子集）。

## 五、分析面板与敏感性口径

### 5.1 面板定义与计数

基础联合面板：RT 率文件中 `classif1 = Migrant status: Total`，同国同年男、女两性非缺失，且致死与非致死的男女四条率都有。

| 口径 | 定义 | 全期国家年/国家 | 2010–2025 国家年/国家 | 说明 |
|---|---|---:|---:|---|
| 基础联合面板（排除前） | 男女×致死非致死齐全（Migrant Total） | 692 / 70 | 389 / 65 | 阶段1复核值；仅作流程对照 |
| 排除异常 | EX1–EX4 共 7 个国家—年（5 国涉及；South Africa 整国退出） | −7 / −1（净） | −4 / −2 | 保留在 `analysis_dataset.csv`，`excluded_anomaly=TRUE` |
| **全部分析面板**（有效口径不限） | `analytic_panel=TRUE` | **685 / 69** | **385 / 63** | 敏感性2：不限制 coverage，只排除异常 |
| **主口径：double Reported** | 致死=Reported 且非致死=Reported | **513 / 52** | **299 / 48** | 主分析；`main_double_reported=TRUE` |
| **较宽敏感性：明示 Reported/Compensated** | 两指标均 ∈{Reported, Compensated}（可混合） | **629 / 60** | **337 / 54** | 敏感性1；比主口径多 112 双 Compensated + 4 Mixed = 116 行 |
| 双 Compensated 子样本 | 致死=Compensated 且非致死=Compensated | 112 / 16 | 见 `table_coverage_by_year.csv` | <20 国，仅描述，不单独做主推断 |
| 敏感性3：保留 EX4 | 仅排除 EX1–EX3（保留 Czechia 2010、Slovakia 2008） | 687 / 69 | — | 用于检验 EX4 对描述统计影响极小（见下表） |

主口径样本时间跨 1990–2025（36 个年份）；2000–2025 为 460/51，2015–2025 为 199/45，2020–2025 为 122/36。全部国家名单见 `counts_stage2.json → panel.*.countries_list`。

### 5.2 每年覆盖描述（2010–2025；完整 1990–2025 见表 `table_coverage_by_year.csv`）

| 年份 | 有效分析国家年/国家 | 主口径 double Reported 国家年/国家 | 双 Compensated | 明示 Reported/Compensated（双边） | 双边 Unspecified | Mixed | 主口径占有效（%） |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 20 / 20 | 17 / 17 | 2 | 19 | 0 | 1 | 85.0 |
| 2011 | 26 / 26 | 23 / 23 | 3 | 26 | 0 | 0 | 88.5 |
| 2012 | 21 / 21 | 18 / 18 | 3 | 21 | 0 | 0 | 85.7 |
| 2013 | 24 / 24 | 22 / 22 | 2 | 24 | 0 | 0 | 91.7 |
| 2014 | 23 / 23 | 20 / 20 | 2 | 22 | 0 | 1 | 87.0 |
| 2015 | 24 / 24 | 23 / 23 | 1 | 24 | 0 | 0 | 95.8 |
| 2016 | 18 / 18 | 17 / 17 | 1 | 18 | 0 | 0 | 94.4 |
| 2017 | 14 / 14 | 11 / 11 | 3 | 14 | 0 | 0 | 78.6 |
| 2018 | 18 / 18 | 12 / 12 | 3 | 15 | 2 | 1 | 66.7 |
| 2019 | 20 / 20 | 14 / 14 | 3 | 17 | 3 | 0 | 70.0 |
| 2020 | 24 / 24 | 15 / 15 | 2 | 19 | 4 | 3 | 62.5 |
| 2021 | 30 / 30 | 20 / 20 | 1 | 22 | 6 | 3 | 66.7 |
| 2022 | 33 / 33 | 22 / 22 | 3 | 25 | 6 | 2 | 66.7 |
| 2023 | 30 / 30 | 20 / 20 | 3 | 23 | 4 | 3 | 66.7 |
| 2024 | 32 / 32 | 23 / 23 | 3 | 26 | 4 | 2 | 71.9 |
| 2025 | 28 / 28 | 22 / 22 | 0 | 22 | 3 | 2 | 78.6 |

注：2010–2025 每年分析国家数等于国家年数（全部为该年不重复国家）；有效样本 2010 年 20 个至 2017 年谷底 14 个、2022 年峰值 33 个。1990–2009 合计有效 300 国家年（主口径 214）；覆盖注释缺失（Unspecified）在 2018 年后明显增加，使主口径占比由 2010–2016 的约 85%–96% 降至 2017–2025 的约 62%–79%，使用时必须注意年份间构成变化（近年主口径样本向覆盖信息完整国家偏移）。

## 六、描述性性别比初表

### 6.1 定义与零值处理

- **性别比** = 男性率 / 女性率（同年同国同口径官方率），>1 表示男性率更高；等价于同口径下男/女案件数比。`ratio_of_ratios` = 致死性别比 / 非致死性别比。
- **零值处理（计数加性 Haldane–Anscombe）**：若某国家—年官方率 Male>0、Female=0，则用官方 NB 案件数计算 `(cases_M + 0.5) / (cases_F + 0.5)`；若某性别 NB 案件数为缺失但其官方率为 0，按该性别案件数=0 处理（零率意味着零案件）；若阳性性别的 NB 计数缺失则该行记为 NaN（实际分析面板无此情况）。Fatal：分析面板 22 行女性零值采用该校正（主口径 14 行），另有 13 行两性均为 0；非致死：无单侧零值，1 行两性均为 0（Croatia 2009）。
- **两性均为 0** 时 Haldane–Anscombe 比值恒为 1、不含性别差距信息，故所有比值汇总均**剔除 both_zero 行**并单列其行数：分析面板致死 13 行（Monaco 2025；Netherlands Antilles 1995–1997、1999；Saint Vincent and the Grenadines 2000–2007），非致死 1 行（Croatia 2009）；主口径致死 10 行、非致死 0 行。
- 其余男女均>0的行直接使用原始率比，不做任何校正。未校正的 `ratio_*_raw` 同时保留，敏感性列仅用两性均正的行（raw positive-only）；零校正对中位数几乎无影响（见 6.2）。

### 6.2 总体描述表（国家—年等权，未加权）

| 口径 | 结局 | 国家年/国家 | 有效比值 n | 零校正 n | 双零剔除 | 中位 M/F [Q1, Q3] | 几何均值 | M/F<1 n (%) | raw 正例 n；中位 [Q1,Q3] |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 全部分析面板 | 致死 | 685 / 69 | 672 | 22 | 13 | 13.000 [9.156, 19.667] | 12.894 | 0 (0.0%) | 650；13.000 [9.135, 19.265] |
| 全部分析面板 | 非致死 | 685 / 69 | 684 | 0 | 1 | 2.292 [1.771, 3.002] | 2.379 | 18 (2.63%) | 684；2.292 [1.771, 3.002] |
| **主口径：double Reported** | **致死** | **513 / 52** | **503** | **14** | **10** | **13.032 [9.174, 19.667]** | **13.135** | **0 (0.0%)** | 489；13.000 [9.182, 19.298] |
| **主口径：double Reported** | **非致死** | **513 / 52** | **513** | **0** | **0** | **2.402 [1.745, 3.046]** | **2.393** | **18 (3.51%)** | 513；2.402 [1.745, 3.046] |
| 敏感性1：明示 Reported/Compensated | 致死 | 629 / 60 | 619 | 16 | 10 | 13.000 [9.118, 19.327] | 12.768 | 0 (0.0%) | 603；12.967 [9.118, 19.121] |
| 敏感性1：明示 Reported/Compensated | 非致死 | 629 / 60 | 628 | 0 | 1 | 2.292 [1.760, 2.967] | 2.333 | 18 (2.87%) | 628；2.292 [1.760, 2.967] |
| 描述：双 Compensated | 致死 | 112 / 16 | 112 | 2 | 0 | 11.633 [7.964, 17.000] | 11.109 | 0 (0.0%) | 110；11.550 [7.893, 16.917] |
| 描述：双 Compensated | 非致死 | 112 / 16 | 112 | 0 | 0 | 2.060 [1.794, 2.380] | 2.083 | 0 (0.0%) | 112；2.060 [1.794, 2.380] |
| 敏感性3：保留 EX4（687 行） | 致死 | 687 / 69 | 674 | 22 | 13 | 13.000 [9.115, 19.640] | 12.808 | 1 (0.15%) | 652；13.000 [9.108, 19.199] |
| 敏感性3：保留 EX4（687 行） | 非致死 | 687 / 69 | 686 | 0 | 1 | 2.294 [1.774, 3.000] | 2.379 | 18 (2.62%) | 686；2.294 [1.774, 3.000] |

### 6.3 按 coverage 分层（全部分析面板 685 行；国家—年等权）

| coverage_pair | 国家年/国家 | 致死：有效 n（零校正） | 致死中位 [Q1,Q3] | 致死几何均值 | 致死 M/F<1 | 非致死：有效 n | 非致死中位 [Q1,Q3] | 非致死几何均值 | 非致死 M/F<1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Reported+Reported（主口径）** | 513 / 52 | 503（14） | 13.032 [9.174, 19.667] | 13.135 | 0 | 513 | 2.402 [1.745, 3.046] | 2.393 | 18 (3.51%) |
| Compensated+Compensated | 112 / 16 | 112（2） | 11.633 [7.964, 17.000] | 11.109 | 0 | 112 | 2.060 [1.794, 2.380] | 2.083 | 0 |
| Mixed | 22 / 11 | 22（3） | 15.643 [9.962, 23.125] | 15.206 | 0 | 21 | 2.218 [1.454, 2.873] | 2.819 | 0 |
| Unspecified_both | 36 / 11 | 33（2；双零剔3） | 14.610 [7.488, 24.155] | 14.744 | 0 | 36 | 2.208 [1.980, 4.522] | 2.933 | 0 |
| Other_explicit（非标准/受限） | 2 / 2 | 2（1） | 10.917 [7.958, 13.875] | 9.174 | 0 | 2 | 3.514 [3.295, 3.733] | 3.487 | 0 |

描述性观察：主口径与双 Compensated 的该死比中位分别为 13.03 与 11.63，非致死比中位 2.40 与 2.06；不同 coverage 组间点估计差异有限且各组国家构成不同（双 Compensated 仅 16 国且多为较早年份），不能解释为 coverage 的因果效应。非致死率男<女的 18 行集中在少数国家（如 Denmark 2021–2022、Mexico 2019–2025、Ukraine 2020–2021 等，具体逐行见 `analysis_dataset.csv` 的 `ratio_nonfatal<1`）；致死率在排除 EX2/EX4 后**没有**任何国家—年男率低于女率。

### 6.4 按年份（主口径 double Reported，2010–2025；国家—年等权）

| 年份 | 国家年/国家 | 致死有效 n | 致死中位 [Q1,Q3] | 非致死有效 n | 非致死中位 [Q1,Q3] | 配对 n | RoR 中位 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 17 / 17 | 17 | 10.77 [8.53, 19.86] | 17 | 2.07 [1.64, 2.92] | 17 | 5.06 |
| 2011 | 23 / 23 | 23 | 14.91 [7.89, 17.87] | 23 | 2.42 [1.66, 3.20] | 23 | 5.55 |
| 2012 | 18 / 18 | 18 | 17.26 [9.09, 26.21] | 18 | 2.26 [1.41, 2.94] | 18 | 7.08 |
| 2013 | 22 / 22 | 22 | 12.47 [10.22, 17.87] | 22 | 2.38 [1.78, 3.42] | 22 | 5.96 |
| 2014 | 20 / 20 | 20 | 11.52 [9.31, 19.12] | 20 | 2.42 [1.70, 2.90] | 20 | 6.76 |
| 2015 | 23 / 23 | 23 | 13.00 [10.12, 20.91] | 23 | 2.16 [1.66, 3.00] | 23 | 6.20 |
| 2016 | 17 / 17 | 17 | 11.12 [8.43, 16.00] | 17 | 2.07 [1.51, 2.91] | 17 | 7.09 |
| 2017 | 11 / 11 | 11 | 9.50 [8.10, 18.52] | 11 | 1.96 [1.53, 2.70] | 11 | 6.50 |
| 2018 | 12 / 12 | 12 | 11.79 [9.38, 19.74] | 12 | 2.28 [1.88, 3.54] | 12 | 4.75 |
| 2019 | 14 / 14 | 14 | 11.32 [8.36, 18.15] | 14 | 1.99 [1.61, 2.73] | 14 | 6.17 |
| 2020 | 15 / 15 | 15 | 13.13 [6.56, 17.94] | 15 | 1.90 [1.52, 2.23] | 15 | 5.76 |
| 2021 | 20 / 20 | 20 | 11.68 [8.81, 16.62] | 20 | 1.93 [1.53, 2.55] | 20 | 5.73 |
| 2022 | 22 / 22 | 22 | 13.00 [9.16, 25.36] | 22 | 1.85 [1.57, 2.58] | 22 | 6.82 |
| 2023 | 20 / 20 | 20 | 15.79 [9.18, 23.56] | 20 | 1.99 [1.46, 2.42] | 20 | 8.34 |
| 2024 | 23 / 23 | 23 | 14.75 [11.15, 25.64] | 23 | 1.92 [1.67, 2.25] | 23 | 8.07 |
| 2025 | 22 / 22 | 21 | 9.17 [6.94, 15.00] | 22 | 1.77 [1.46, 2.16] | 21 | 4.81 |

2010–2025 主口径逐年国家数 11–23，2020 年后致死性别比中位在 9.2–15.8 间波动、非致死中位从 2.07（2010）缓降至 1.77（2025）；由于国家构成逐年变动、2017 年与 2018 年样本骤减，这些年份差异只能作为描述性线索，不能当作趋势估计。全部分析面板（685 行）及全部年份 1990–2025 的逐年表见 `table_sex_ratio_by_year.csv`。

### 6.5 致死 vs 非致死配对比较（同一国家—年）

对同一国家—年的 `log(ratio_fatal) − log(ratio_nonfatal)` 做双侧 Wilcoxon 符号秩检验；Spearman 相关基于平滑后比值（raw-positive-only 列排除零校正行，仅作敏感性）。

| 样本 | 配对 n / 国家 | 中位致死比 | 中位非致死比 | RoR 中位 [Q1,Q3] | RoR 几何均值 | 致死比>非致死比（%） | Wilcoxon p | Spearman ρ（p） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 全部分析面板 | 671 / 67 | 13.000 | 2.265 | 5.727 [3.530, 8.779] | 5.451 | 97.17% | 1.08e-109 | 0.256（1.57e-11） |
| **主口径 double Reported** | **503 / 50** | **13.032** | **2.396** | **5.651 [3.686, 8.617]** | **5.520** | **97.61%** | **1.17e-82** | **0.291（2.77e-11）** |
| 敏感性1：明示 Reported/Compensated | 618 / 58 | 13.000 | 2.273 | 5.730 [3.672, 8.760] | 5.500 | 97.25% | 3.00e-101 | 0.276（2.66e-12） |
| 分层：Compensated+Compensated | 112 / 16 | 11.633 | 2.060 | 5.965 [3.514, 8.961] | 5.334 | 95.54% | 7.21e-20 | 0.066（0.491） |
| 分层：Mixed | 21 / 10 | 16.321 | 2.218 | 7.313 [2.642, 10.086] | 5.398 | 90.48% | 1.34e-05 | 0.024（0.918） |
| 分层：Unspecified_both | 33 / 10 | 14.610 | 2.072 | 3.722 [2.695, 9.999] | 5.090 | 100% | 2.33e-10 | 0.195（0.277） |
| 主口径 raw-positive-only 敏感性 | 489 / 47 | 13.000 | 2.396 | 5.640 [3.691, 8.410] | 5.478 | 98.16% | 8.16e-81 | 0.321（3.48e-13） |
| 全部分析面板 raw-positive-only 敏感性 | 649 / 62 | 13.000 | 2.254 | 5.727 [3.568, 8.703] | 5.434 | 97.69% | 1.04e-106 | 0.279（4.19e-13） |

描述性要点：各 coverage 层内致死性别比均约为非致死性别比的 5–6 倍；主口径中位 RoR 5.65、97.6% 的配对致死比高于非致死比（p=1.17e-82，仅描述配对差异）；两结局的性别比仅弱至中等正相关（Spearman 0.291，p=2.8e-11）。但分层内相关在双 Compensated（0.066，p=0.49）、Mixed（0.024）与 Unspecified（0.195）均不显著，只有 Reported+Reported 主口径保持显著，提示这种相关对覆盖口径/样本构成敏感。原始未校正的阶段1探索性 Spearman（0.276）与全部分析面板 raw 值（0.279）接近，但剔除了异常后略升、主口径为 0.321。

## 七、缺口、未完成事项与复现

### 7.1 缺口（如实记录）

1. **外部分母/就业数据未另行下载**：任务允许的“工作相关分母/就业数据文件”本阶段只取得并核验了 ILOSTAT 的 `INJ_WORK_SEX_MIG_NB_A`（121 国）；未下载 ILOSTAT 的按性别就业总量（如 EMP 系列）或 World Bank/劳动力调查就业数来交叉验证 WORK。`INJ_WORK` 在 118/692 行缺失、有效复算仅 154（致死）/443（非致死），因此分母核验的全国覆盖不完整；后续可补取就业人数并对官方率隐含分母做第三方对账。
2. **SDG_F881_SEX_MIG_RT_A / SDG_N881_SEX_MIG_RT_A 未下载比对**：阶段1已指出其行数/国家数与 OSH 版 INJ 文件不同（111/109 国 vs 131/126）；是否与 INJ 序列一致未在本阶段核验。
3. **多指标联合覆盖不足**：Migrants / Non migrants × 性别仅 17 国（阶段1），本阶段未展开；移民身份×经济活动、就业×行业（如按性别行业结构）未纳入。
4. **口径注释缺失不能解释为“口径相同”**：分析面板 coverage 未明示 88/685（12.8%，含 Mixed 中一方缺失）；分母未明示约 54%；参考人群未明示约 65%；主口径中仍有 46–49% 的 `note_source` 缺失；未依据来源/年份/国别元数据补全。
5. **EX4 的根因仍为推断**：Czechia 2010 与 Slovakia 2008 的致死女性发布率与“女性案件数/女性 WORK 分母”矛盾、而 Total 与男性/非致死一致，最可能是女性死亡数或率计算/发布错误；未向 ILOSTAT 或国家来源求证，故只作数据质量排除并保留敏感性；`sens_incl_EX4` 显示保留两行时结果几乎不变（致死中位仍 13.00，仅多 1 行 M/F<1）。
6. **EX1 的分母根因**：Finland WORK 2009–2010 约为邻年 1/100，是报送单位/缩放错误还是其他原因未向 ILOSTAT 核实；本阶段只按数值证据排除该两国家—年，并保留原始件与哈希。
7. **统计范围**：所有描述统计为未加权国家—年分布；未做国家聚类/加权/回归/时间趋势检验；Wilcoxon/Spearman p 值仅用于描述配对差异与相关强度，不构成因果推断或实质假设检验。

### 7.2 复现与文件清单（均在本目录）

| 文件 | 内容 |
|---|---|
| `download_ilostat.py` | 从 ILOSTAT API 下载 3 个 NB/WORK 文件到 `raw/`，写 `download_log.json`（URL、时间、HTTP、字节、SHA256） |
| `build_stage2.py` | 唯一主构建脚本：读取 `raw/` 与阶段1缓存率文件、TOC；重算分母核对、异常规则、口径编码、面板标志、性别比与零校正、全部表格与 `counts_stage2.json`/CSV；使用 Python 3.14、pandas 3.1.1、numpy 2.5.3、SciPy |
| `raw/INJ_FATL_SEX_MIG_NB_A.csv`、`raw/INJ_NFTL_SEX_MIG_NB_A.csv`、`raw/INJ_WORK_SEX_MIG_NB_A.csv` | 本阶段新下载的官方原始件（只读保存） |
| `download_log.json` | 下载日志（含 URL/时间/哈希） |
| `analysis_dataset.csv` | **全部 692 个联合国家—年的编码数据集（89 列）**：国家、年份、官方致死/非致死男/女/Total 率、NB 案件数、WORK 参考人群（千人）、重算率与重算/发布比、口径原始文本与代码、coverage_pair、分母/参考人群代码、类型/死亡窗/缺勤/来源/obs_status、`anomaly_rule`、`excluded_anomaly`、`analytic_panel`、`main_double_reported`、`sens_explicit_repcomp`、`sens_all_coverage`、`sens_double_compensated`、`sens_incl_EX4`、`work_denominator_unreliable`、零值模式、`ratio_*_raw`、平滑 `ratio_fatal`/`ratio_nonfatal`、`ratio_method_*`、`ratio_of_ratios`、`log_ratio_*` |
| `analysis_main_panel.csv` | 主口径子集：513 行 × 同列（`main_double_reported=TRUE`） |
| `counts_stage2.json` | 机器可读计数汇总：下载日志与文件元数据/TOC 核对、联合面板计数、性别注释一致性、分性别/分结局重算与状态计数、31 行 WORK 不可靠标志、EX1–EX4 规则与逐行证据、编码表与分布、各口径面板计数（全期/分时期/国家名单）、逐年年覆盖计数、零值处理与逐行零校正、总体/分层/逐年/配对描述表、局限清单 |
| `table_sex_ratio_overall.csv` | 各口径（全部分析面板、主口径、敏感性1、双 Compensated、保留 EX4）分致死/非致死的性别比汇总（n、中位、IQR、几何均值、<1 数、raw 正例、零校正数） |
| `table_sex_ratio_by_coverage.csv` | 5 个 coverage_pair 层的性别比汇总（致死/非致死） |
| `table_sex_ratio_by_year.csv` | 逐年（1990–2025）两口径（主口径、全部分析面板）的性别比中位/IQR/RoR |
| `table_coverage_by_year.csv` | 逐年 coverage 描述（基础联合、排除、有效、主口径、双 Compensated、双边明示、Unspecified、Mixed、Other、主口径占比） |
| `table_paired_fatal_vs_nonfatal.csv` | 致死与非致死配对比较（Wilcoxon、Spearman、RoR 分位数、分层） |
| `table_anomaly_rows.csv` | 7 个被排除异常行的全部原始字段与重算结果 |

验证：`counts_stage2.json` 可由 `python -X utf8 build_stage2.py` 完整重建；脚本退出码 0；`analysis_dataset.csv` 为 692 行 × 89 列、无重复列名，主口径 513 行，`analytic_panel` 685 行，`ratio_fatal/ratio_nonfatal` 在 `analytic_panel` 中无缺失（双零行用 `both_zero_*` 标记并在汇总时剔除）。
