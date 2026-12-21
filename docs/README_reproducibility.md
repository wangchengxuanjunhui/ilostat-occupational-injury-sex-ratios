# README — ILOSTAT 复现说明（reproducibility package）

本目录是 `论文流水线/阶段2-ILOSTAT` 与 `阶段3-ILOSTAT/figures` 既有分析与作图的**可复现说明包**（task-36；task-40 同步 obs_status 核查结论与稿件 v0.4 / review_copy_v04），对应 `报告规范清单_STROBE_RECORD.md` 中 RECORD 6.1 / 6.2 / 7.1 / 12.2 / 22.1 可补部分。它不修改稿件、原始数据与既有结果；未公开仓库地址/作者信息，未设定许可证。**当前 canonical 稿件为 `Manuscript_draft_v0.4.md`**（v0.3 作为历史版本保留于清单）。

## 1. 包内文件

| 文件 | 用途 |
|---|---|
| `Codebook_and_algorithms.md` | 完整变量字典；自由文本→coverage/分母/参考组代码的关键词与优先级（含代码行号）；explicit/identical 标志；`692→685→513→503` 可执行筛选流程；EX1–EX4 阈值/排除/保留；零值/双零、未加权、聚类/CI/bootstrap；明确列出未做的效度验证 |
| `Data_and_code_manifest.json` | 所有原始/缓存/派生/脚本/图/文档文件的相对路径（相对工作区根）、字节数、SHA-256、生成关系（输入→脚本→输出）、外部计算、未做事项 |
| `README_reproducibility.md` | 本文件：复现命令顺序、依赖版本、预计资源、仅阶段3外部计算清单 |
| `verify_reproducibility.py` | 只读校验脚本：清单哈希、各 JSON 记录的哈希、原始文件行数/国家数/重复键、样本计数、编码交叉表、公式、模型 JSON 关键值、图像尺寸；不写任何文件 |
| `build_manifest.py` | 重新计算字节数/SHA-256 并生成 `Data_and_code_manifest.json` |
| `obs_status_resolution.md` | task-37 结论：原始 5 文件共 15 行非空 obs_status 标记，0 行进入 692/513/503；保守剔除样本与主分析相同（H1/A1/A2 变化 ≤2.3×10⁻¹⁴）；派生两列只反映入样率行的状态（全空）；v0.4 同步说明 |
| `verification_log.md` | 最近一次（task-40 同步后）本机运行 `verify_reproducibility.py` 的结果与关键计数对账 |

## 2. 环境与依赖

- 本机实测环境：Windows；**Python 3.14.7**；pandas 3.1.1；numpy 2.5.3；scipy 1.18.1；statsmodels 0.15.0；matplotlib 3.11.2；Pillow 12.3.0。
- 脚本依赖：`download_ilostat.py` 仅标准库（urllib、json、hashlib）；`build_stage2.py` 用 pandas/numpy/scipy（statsmodels 不用）；`model.py`、`稳健性补充.py` 用 numpy/pandas/scipy/statsmodels；`make_figures.py` 用 matplotlib/Pillow/numpy/pandas；`verify_reproducibility.py` 用 pandas/numpy/Pillow；`build_manifest.py` 仅标准库。
- 固定随机种子：`SEED=20261218`，主 bootstrap B=499（详见 Codebook §8）。`figure_sources.json → meta.software` 与 `模型结果.json → meta.software` 记录一致版本。
- 运行目录：**`build_stage2.py` 必须从工作区根目录（`论文流水线/` 的父目录）运行**，因为 `CACHE='_src/cluster/paper-radar/_cache'` 是相对路径（L11）；其余脚本以 `__file__` 定位，可在任意目录运行。以下命令均假设当前目录为工作区根。

## 3. 数据布局（相对工作区根）

```
论文流水线/阶段2-ILOSTAT/raw/INJ_FATL_SEX_MIG_NB_A.csv      # 2,632,815 bytes  (download_ilostat.py 下载)
论文流水线/阶段2-ILOSTAT/raw/INJ_NFTL_SEX_MIG_NB_A.csv      # 3,004,896 bytes
论文流水线/阶段2-ILOSTAT/raw/INJ_WORK_SEX_MIG_NB_A.csv      # 1,498,352 bytes
_src/cluster/paper-radar/_cache/INJ_FATL_SEX_MIG_RT_A.csv    # 1,664,991 bytes  (上游 round-002 缓存，只读)
_src/cluster/paper-radar/_cache/INJ_NFTL_SEX_MIG_RT_A.csv    # 1,674,364 bytes
_src/cluster/paper-radar/_cache/ilostat_toc.csv              # 2,732,402 bytes  (仅用于 TOC 核对)
```

## 4. 复现命令顺序

> 警告：步骤 0a、1–4 会**覆盖**各自目录中的同名输出文件。若只想核验现有结果，请先运行步骤 5（只读），并尽量在副本目录中重跑。本包没有重跑这些脚本。

**步骤 0a｜重新下载 3 个 NB/WORK 原始文件**（仅当没有 `raw/` 时；会覆盖 raw 与 download_log.json）：
```bash
python -X utf8 论文流水线/阶段2-ILOSTAT/download_ilostat.py
```
- 下载 `INJ_FATL_SEX_MIG_NB_A`、`INJ_NFTL_SEX_MIG_NB_A`、`INJ_WORK_SEX_MIG_NB_A`，日志记录 URL/时间/HTTP/bytes/SHA-256。**不下载 RT 两个率文件，也不下载 TOC**。

**步骤 0b｜准备上游缓存的 RT 率文件与 TOC**（无存档下载脚本）：
- 确认 `_src/cluster/paper-radar/_cache/` 存在 `INJ_FATL_SEX_MIG_RT_A.csv`、`INJ_NFTL_SEX_MIG_RT_A.csv`、`ilostat_toc.csv`，其 bytes/SHA-256 与清单一致（上游 round-002 于 2026-12-18 09:00–09:03 +08:00 缓存）。两 RT 指标同属 ILOSTAT 公开端点（同一 URL 模式 `https://rplumber.ilo.org/data/indicator/?id=<RT_ID>&type=label&format=.csv`），但本次未重新下载，故只以清单哈希为准。

**步骤 1｜构建分析数据集与全部计数/描述表**（约 692 行，从工作区根运行）：
```bash
python -X utf8 论文流水线/阶段2-ILOSTAT/build_stage2.py
```
产出（`阶段2-ILOSTAT/`）：`analysis_dataset.csv`（**692 × 89**）、`analysis_main_panel.csv`（**513 × 89**）、`counts_stage2.json`、`_stage2_j.pkl` 及 6 张表：`table_sex_ratio_overall.csv`、`table_sex_ratio_by_coverage.csv`、`table_sex_ratio_by_year.csv`、`table_coverage_by_year.csv`、`table_paired_fatal_vs_nonfatal.csv`、`table_anomaly_rows.csv`。脚本 L127 断言基础联合面板恰为 692 行；预期退出码 0。关键中间计数（应出现/可核对）：base 692/70 → excluded 7/5 → analytic 685/69 → main_double_reported 513/52 → 配对 503/50。

**步骤 2｜主模型（H1 + Model A/B + bootstrap + H3）**：
```bash
python -X utf8 论文流水线/阶段2-ILOSTAT/model.py
```
读取 `analysis_dataset.csv`（L17 断言 692 行），覆盖写出 `模型结果.json`（98,477 bytes）。`_model_log.txt` 是某次运行的 stdout 捕获，内含 "bootstrap done in 2.0 s"、四个 bootstrap 均 499 valid。核心预期：主配对 503/50；RoR 几何均值 5.520（95% CI 4.714–6.464）；RoR>1 为 491/503；A1 fatal β 1.7084（SE 0.0806）；A2 交互 β 0.0142（SE 0.0053, p=0.0103）；B1 交互 β 0.0250（SE 0.1734）；B2 β 0.0259（SE 0.1712）；B3 β 0.0251。详见 `模型结果.json`。

**步骤 3｜稳健性补充与 MDE**：
```bash
python -X utf8 论文流水线/阶段2-ILOSTAT/稳健性补充.py
```
读取 `analysis_dataset.csv` 与 `模型结果.json`（只读），覆盖写出 `稳健性补充结果.json`（48,666 bytes）。含同明示分母 214/27（RoR 4.929）、同明示参考组 189/32（6.39）、两者同时 27/8（4.65）、留一国家 RoR 范围 5.379–5.726、≥3 年 38/485、≥5 年 32/465、MDE（B1 1.64 / B2 1.63 / B3 1.62）。

**步骤 4｜生成图 1–4 与图件溯源**：
```bash
python -X utf8 论文流水线/阶段3-ILOSTAT/figures/make_figures.py
```
读取 `模型结果.json`、`稳健性补充结果.json`、`counts_stage2.json`、`analysis_dataset.csv`（L68–72）；写出 `Figure1..4.png` 与 `Figure1..4.tif`（600 dpi，白底，TIFF RGB LZW）与 `figure_sources.json`（记录四个输入 SHA-256 和绘制数值）。像素：Fig1 4320×5160；Fig2 4320×2280；Fig3 4320×5880；Fig4 4320×4680。

**步骤 4b｜obs_status 原始标记核查与剔除敏感性（task-37，只写一个 JSON）**：
```bash
python -X utf8 论文流水线/阶段2-ILOSTAT/obs_status敏感性.py
```
只读 5 个原始指标文件、`analysis_dataset.csv`、`模型结果.json`，写出 `obs_status敏感性结果.json`（30,567 bytes；约数秒）；说明报告为 `obs_status敏感性分析.md`，结论摘要见 `obs_status_resolution.md`。实测：原始 15 行非空 `obs_status.label`（NZ 女性致死计数 7、UK 女性致死率 5、Moldova 2011 非致死计数 3）全部在基础面板之外；剔除前后 692/513/503 不变，H1/A1/A2 变化 ≤2.3×10⁻¹⁴；`analysis_dataset.csv` 未改动。

**步骤 5｜只读核验（任何时候均可运行）**：
```bash
python -X utf8 论文流水线/阶段3-ILOSTAT/reproducibility/verify_reproducibility.py
```
校验清单全部文件 bytes/SHA-256、download_log / counts_stage2 / figure_sources 中记录的哈希、原始文件行数与重复键、TOC 一致性、形状/样本计数/编码交叉表/公式、模型与稳健性 JSON 关键值、`obs_status敏感性结果.json`（15 行标记、0 入样、空剔除集、差值 ≤2.3×10⁻¹⁴、原始文件 obs_status 计数与派生两列全空）、图像字节与像素。不写任何文件；退出码 0 表示全部 PASS。结果见 `verification_log.md`。

**步骤 6｜（如有任何被清单列出的文件被修改后）重建清单**：
```bash
python -X utf8 论文流水线/阶段3-ILOSTAT/reproducibility/build_manifest.py
```
随后重跑步骤 5。清单不自含其自身与 `verification_log.md` 的哈希。

## 5. 预计资源

| 步骤 | 时间/内存/磁盘（规模依据） |
|---|---|
| 0a 下载 | 3 个 HTTP GET，共约 7.14 MB；日志记录 09:27:30–09:27:40（约 10 s 含 1 s 间隔），网络/内存可忽略 |
| 0b 缓存 | 已在磁盘；RT+TOC 约 6.07 MB |
| 1 build_stage2.py | 单进程、纯 pandas/numpy，692×89 表与 5 个原始 CSV（共 ~10.8 MB）；**预计** CPU 数秒–<1 分钟、内存 <1 GB（本包未重跑计时，故为预计值）；输出 CSV+JSON 约 1.3 MB（另有 0.47 MB pickle） |
| 2 model.py | **实测**日志：四次 499 国家整群 bootstrap 共 “bootstrap done in 2.0 s”（`_model_log.txt`）；整个脚本**预计**数秒–<1 分钟、<1 GB；输出 98 KB |
| 3 稳健性补充.py | 50+50 次留一国家重拟合 + 两次 499 bootstrap；**预计**数秒–<1 分钟、<1 GB；输出 49 KB |
| 4 make_figures.py | 4 张 600 dpi 图（最大 4320×5880）；**预计**数十秒–约 2 分钟、<1.5 GB 内存；输出 PNG+TIFF 共约 10.2 MB（大小取自 figure_sources.json） |
| 4b obs_status敏感性.py | 读 5 个原始 CSV（~10.8 MB）+ 692 行数据集，重算 H1/A1/A2；**预计**数秒、<0.5 GB；输出 30.6 KB JSON（脚本说明“约数秒”） |
| 5 verify | **实测**本机 <约 10 s、内存 <0.5 GB（仅读取） |
| 合计 | 原始输入（raw 7.14 MB + 缓存 6.07 MB）约 13.2 MB；派生数据/JSON/表约 1.8 MB；图约 10.2 MB；单机 <2 GB 内存即可完成全流程 |

## 6. 哪些仅是阶段3/外部计算（未由阶段2存档脚本生成）

1. **任务29独立审阅重算值（仅文字记录；未找到单独存档脚本）**：稿件 v0.2/v0.3 的 Results 3.5 与 Table 4B 中若干数值，是审阅阶段从 `analysis_dataset.csv` 重算并写入 `对抗自审.md` 与 `Revision_notes_v0.2.md` §4.3，作者在 v0.2 又只读复核的；`阶段1`/`阶段2` 脚本、`make_figures.py` 与 `_src` 均未检索到对应独立脚本（2026-12-18 搜索）。包括：
   - 国家均值 Pearson r 的 Fisher z 95% CI（−0.33 至 0.23，r=−0.054315, n=50）；留一国家 r 范围（−0.113 至 +0.038）；
   - year-weighted Pearson r（+0.165）；≥5 年国家 r（+0.232, p=0.202, n=32）；≥10 年国家 r（+0.300, p=0.164, n=23）；
   - 国家内去均值后的国家-年 log 比值 Pearson r（+0.327, p=5.7×10⁻¹⁴）；
   - 调整 R²（k=50, n=503：0.299 / 0.591 / 0.457，由 H3 unadjusted R² 推导）；
   - HA 校正极值汇总（Portugal 2024 致死性别比 241、RoR 114.6；14 个 HA 行中位 21、11/14 RoR>1；raw-positive 最大 60 Azerbaijan 2007）；
   - v0.2 修订的配对样本非致死中位数/IQR 2.40（1.74–3.04）、17/503 非致死比<1；国家年限 1–4 年的国家 18/50 等描述。
   **本包未重算也未改这些数字**；如需完全复现它们，需要另行补存对应脚本（本次不在写域内）。
2. **已存档但属阶段3的进程内计算**：`figures/make_figures.py` 直接由 `analysis_dataset.csv` 重算国家几何均值并用断言与 H3 核对（L98–103、L615–616、L663–664），其输出与输入哈希均记录在 `figure_sources.json`；属已归档脚本，不是“外部无脚本计算”。
3. **阶段1上游探索**：`阶段1-ILOSTAT/` 的可行性计数与候选比较（如 `build_final_counts.py`、`ilostat_feasibility_counts.json`、`_FATL_tagged.csv` 等）不属于本重现链；本包仅在清单列出 `build_final_counts.py` 与 `ilostat_feasibility_counts.json` 作上游溯源。
4. **稿件数值与表格**：本包不重新核对或改写稿件数字（只读留存 v0.4 与历史 v0.3 哈希，并列入 `review_copy_v04` 交付物与 `obs_status敏感性` 三件）；`Numbers_traceability.md` 记录各数字到阶段2输出的映射。v0.4 仅增两段 obs_status 披露（Methods 2.6、Limitations），未改数据/数字/表图；obs_status 核查与敏感性脚本属阶段2 task-37，已存档（`obs_status敏感性.py`/`obs_status敏感性结果.json`/`obs_status敏感性分析.md`），非外部无脚本计算。

## 7. 复现注意事项与已知边界

- 派生结果对数值库版本/浮点舍入敏感（最后几位小数、bootstrap 重抽样索引序列依赖 numpy PCG64 与调用次数）；同版本同种子应一致，跨版本只保证方向/量级/关键计数一致。清单中的哈希对应**本工作区冻结文件**；重新运行后 JSON/CSV 可能不逐字节相同（本包未验证重跑后字节一致，因为未重跑）。
- `build_stage2.py` 有若干依赖既有文件的硬事实：`CACHE` 相对路径；TOC 文件；assert 692；无重复/范围自动门禁；`obs_status` 两列在 692 行全空（只继承 RT 入样 Male 行状态，未并入 NB 标记）。task-37 已核实原始 15 行标记均在 692 之外、剔除敏感性无变化（`obs_status_resolution.md`）。详见 `Codebook_and_algorithms.md` §7、§9。
- 未做独立效度验证、未双人编码、未算 κ、未与官方分类外部复核；未向 ILOSTAT 核实 EX1–EX4 根因；EX 规则与零值处理在数据检查后确定、未预注册（Codebook §9）。
- 原始大 CSV 仅列字节与 SHA-256，不复制进本包。
- 本包不包含作者个人信息、公开仓库 DOI 或许可证；这些需作者投稿前另行决定（RECORD 22.1 的仓库/声明部分不在本包范围）。
