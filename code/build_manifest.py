# -*- coding: utf-8 -*-
"""Build Data_and_code_manifest.json for the ILOSTAT reproducibility package.

Read-only with respect to all files outside this directory: computes byte size
and SHA-256 of each listed file under the workspace root and writes only
Data_and_code_manifest.json in this directory.
"""
from __future__ import annotations
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # <workspace>/论文流水线/阶段3-ILOSTAT/reproducibility -> <workspace>
TZ = timezone(timedelta(hours=8))
OUT = HERE / "Data_and_code_manifest.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


ENTRIES = [
    # ---------------- raw inputs downloaded in stage 2 ----------------
    dict(id="raw_nb_fatal", path="论文流水线/阶段2-ILOSTAT/raw/INJ_FATL_SEX_MIG_NB_A.csv", stage="stage2", category="raw_input",
         produced_by="ILOSTAT public R API via download_ilostat.py (2026-12-18 09:27:30–09:27:33 +08:00)",
         consumed_by=["build_script"],
         description="ILOSTAT indicator INJ_FATL_SEX_MIG_NB_A: cases of fatal occupational injury by sex and migrant status (raw label CSV; 9,176 data rows, 153 countries)."),
    dict(id="raw_nb_nonfatal", path="论文流水线/阶段2-ILOSTAT/raw/INJ_NFTL_SEX_MIG_NB_A.csv", stage="stage2", category="raw_input",
         produced_by="ILOSTAT public R API via download_ilostat.py (2026-12-18 09:27:34–09:27:37 +08:00)",
         consumed_by=["build_script"],
         description="ILOSTAT indicator INJ_NFTL_SEX_MIG_NB_A: cases of non-fatal occupational injury by sex and migrant status (raw label CSV; 10,095 data rows, 152 countries)."),
    dict(id="raw_work", path="论文流水线/阶段2-ILOSTAT/raw/INJ_WORK_SEX_MIG_NB_A.csv", stage="stage2", category="raw_input",
         produced_by="ILOSTAT public R API via download_ilostat.py (2026-12-18 09:27:38–09:27:40 +08:00)",
         consumed_by=["build_script"],
         description="ILOSTAT indicator INJ_WORK_SEX_MIG_NB_A: workers in the reference group by sex and migrant status, in thousands (raw label CSV; 4,867 data rows, 121 countries)."),
    # ---------------- upstream cache inputs (round-002) ----------------
    dict(id="cache_rt_fatal", path="_src/cluster/paper-radar/_cache/INJ_FATL_SEX_MIG_RT_A.csv", stage="upstream_cache", category="upstream_cache",
         produced_by="upstream round-002 download/cache (2026-12-18 09:00–09:03 +08:00, per counts_stage2.json); not downloaded by download_ilostat.py",
         consumed_by=["build_script", "stage1_build_script"],
         description="ILOSTAT indicator INJ_FATL_SEX_MIG_RT_A: fatal occupational injuries per 100,000 workers by sex and migrant status (rate CSV; 5,033 data rows, 131 countries). Read-only input from stage-1 cache."),
    dict(id="cache_rt_nonfatal", path="_src/cluster/paper-radar/_cache/INJ_NFTL_SEX_MIG_RT_A.csv", stage="upstream_cache", category="upstream_cache",
         produced_by="upstream round-002 download/cache (2026-12-18 09:00–09:03 +08:00, per counts_stage2.json); not downloaded by download_ilostat.py",
         consumed_by=["build_script", "stage1_build_script"],
         description="ILOSTAT indicator INJ_NFTL_SEX_MIG_RT_A: non-fatal occupational injuries per 100,000 workers by sex and migrant status (rate CSV; 4,932 data rows, 126 countries). Read-only input from stage-1 cache."),
    dict(id="cache_toc", path="_src/cluster/paper-radar/_cache/ilostat_toc.csv", stage="upstream_cache", category="upstream_cache",
         produced_by="upstream round-002 cache; not downloaded by download_ilostat.py",
         consumed_by=["build_script", "stage1_build_script"],
         description="ILOSTAT table-of-contents metadata cache; used by build_stage2.py only to compare n.records / n.ref_area against each indicator file (toc_rows_match, toc_ref_area_match)."),
    # ---------------- download metadata ----------------
    dict(id="download_log", path="论文流水线/阶段2-ILOSTAT/download_log.json", stage="stage2", category="download_log",
         produced_by="download_script", consumed_by=["build_script"],
         description="Download log for the three stage-2 raw files: URL, start/finish time, HTTP status, bytes, SHA-256."),
    # ---------------- scripts ----------------
    dict(id="download_script", path="论文流水线/阶段2-ILOSTAT/download_ilostat.py", stage="stage2", category="script",
         produced_by="authored", consumed_by=[],
         description="Downloads the three NB/WORK indicator CSVs into raw/ and writes download_log.json. Does NOT download the two RT rate files or the TOC."),
    dict(id="build_script", path="论文流水线/阶段2-ILOSTAT/build_stage2.py", stage="stage2", category="script",
         produced_by="authored", consumed_by=[],
         description="Main data-build script: reads five indicator CSVs + TOC + download log; constructs the country-year joint panel, metadata coding, reconciliation, anomaly rules, sample flags, zero handling; writes analysis_dataset.csv, analysis_main_panel.csv, counts_stage2.json and six CSV tables."),
    dict(id="model_script", path="论文流水线/阶段2-ILOSTAT/model.py", stage="stage2", category="script",
         produced_by="authored", consumed_by=[],
         description="Primary exploratory models (H1 paired log-RoR with CR1 cluster SE; H2 models A1–A3, B1–B3; 499-replicate country-cluster bootstrap; H3 country heterogeneity). Writes 模型结果.json."),
    dict(id="robustness_script", path="论文流水线/阶段2-ILOSTAT/稳健性补充.py", stage="stage2", category="script",
         produced_by="authored", consumed_by=[],
         description="Robustness supplement: same-denominator / same-reference-group H1 subsets, leave-one-country jackknife, minimum-years subsets, approximate post hoc MDE. Writes 稳健性补充结果.json."),
    dict(id="figures_script", path="论文流水线/阶段3-ILOSTAT/figures/make_figures.py", stage="stage3", category="script",
         produced_by="authored", consumed_by=[],
         description="Generates Figure 1–4 at 600 dpi (PNG + TIFF) from stage-2 JSON outputs and analysis_dataset.csv, and writes figure_sources.json."),
    dict(id="manifest_builder", path="论文流水线/阶段3-ILOSTAT/reproducibility/build_manifest.py", stage="stage3", category="script",
         produced_by="this task (task-36)", consumed_by=[],
         description="Regenerates Data_and_code_manifest.json (bytes, SHA-256, generation relations) from the files on disk."),
    dict(id="verify_script", path="论文流水线/阶段3-ILOSTAT/reproducibility/verify_reproducibility.py", stage="stage3", category="script",
         produced_by="this task (task-36)", consumed_by=[],
         description="Read-only verification: manifest bytes/SHA-256, recorded hashes, key sample counts, coding distributions, model JSON consistency, obs_status sensitivity JSON, figures. Writes nothing."),
    # ---------------- derived data: stage 2 ----------------
    dict(id="analysis_dataset", path="论文流水线/阶段2-ILOSTAT/analysis_dataset.csv", stage="stage2", category="derived_dataset",
         produced_by="build_script", consumed_by=["model_script", "robustness_script", "figures_script", "verify_script"],
         description="Full coded joint country-year panel: 692 rows × 89 columns, including raw and coded metadata, reconciliation results, anomaly/sample flags, zero handling and sex ratios."),
    dict(id="analysis_main_panel", path="论文流水线/阶段2-ILOSTAT/analysis_main_panel.csv", stage="stage2", category="derived_dataset",
         produced_by="build_script", consumed_by=[],
         description="Subset of analysis_dataset.csv with main_double_reported==True: 513 rows × 89 columns (includes 10 fatal both-zero rows; paired valid = 503)."),
    dict(id="stage2_pickle", path="论文流水线/阶段2-ILOSTAT/_stage2_j.pkl", stage="stage2", category="derived_intermediate",
         produced_by="build_script", consumed_by=[],
         description="Intermediate pandas pickle of the coded wide table j written by build_stage2.py before CSV export; not read by downstream scripts."),
    dict(id="counts_json", path="论文流水线/阶段2-ILOSTAT/counts_stage2.json", stage="stage2", category="derived_json",
         produced_by="build_script", consumed_by=["figures_script"],
         description="Machine-readable counts, file metadata, sex-note consistency check, reconciliation results, anomaly rules/rows, coding schema/distributions, panel counts, yearly counts, zero-handling details, descriptive tables, limitations."),
    dict(id="model_json", path="论文流水线/阶段2-ILOSTAT/模型结果.json", stage="stage2", category="derived_json",
         produced_by="model_script", consumed_by=["robustness_script", "figures_script"],
         description="Outputs of model.py: samples, H1 paired comparison, H2 models A and B (with sensitivities), bootstrap results, H3 country heterogeneity, limitations."),
    dict(id="robustness_json", path="论文流水线/阶段2-ILOSTAT/稳健性补充结果.json", stage="stage2", category="derived_json",
         produced_by="robustness_script", consumed_by=["figures_script"],
         description="Outputs of 稳健性补充.py: column checks/sample accounting, H1 identical-denominator/reference-group subsets, jackknife, minimum-years sensitivities, MDE/equivalence bounds, adversarial context checks."),
    dict(id="table_overall", path="论文流水线/阶段2-ILOSTAT/table_sex_ratio_overall.csv", stage="stage2", category="derived_table",
         produced_by="build_script", consumed_by=[], description="Descriptive sex-ratio summary by population/outcome (build_stage2.py lines 239–254)."),
    dict(id="table_by_coverage", path="论文流水线/阶段2-ILOSTAT/table_sex_ratio_by_coverage.csv", stage="stage2", category="derived_table",
         produced_by="build_script", consumed_by=[], description="Sex-ratio summary by coverage_pair on the analytic panel."),
    dict(id="table_by_year", path="论文流水线/阶段2-ILOSTAT/table_sex_ratio_by_year.csv", stage="stage2", category="derived_table",
         produced_by="build_script", consumed_by=[], description="Sex-ratio summary by year for main and analytic populations."),
    dict(id="table_coverage_by_year", path="论文流水线/阶段2-ILOSTAT/table_coverage_by_year.csv", stage="stage2", category="derived_table",
         produced_by="build_script", consumed_by=[], description="Yearly sample and coverage decomposition counts."),
    dict(id="table_paired", path="论文流水线/阶段2-ILOSTAT/table_paired_fatal_vs_nonfatal.csv", stage="stage2", category="derived_table",
         produced_by="build_script", consumed_by=[], description="Descriptive paired fatal-vs-nonfatal comparisons (Wilcoxon, Spearman, RoR quantiles) by sample and coverage stratum."),
    dict(id="table_anomaly", path="论文流水线/阶段2-ILOSTAT/table_anomaly_rows.csv", stage="stage2", category="derived_table",
         produced_by="build_script", consumed_by=[], description="Full records (published rates, counts, WORK, recomputed rates/ratios, statuses, coverage) for the seven EX1–EX4 excluded rows."),
    # ---------------- figures ----------------
    dict(id="fig1_png", path="论文流水线/阶段3-ILOSTAT/figures/Figure1.png", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 1 (sample flow and reporting-coverage decomposition), PNG 600 dpi."),
    dict(id="fig1_tif", path="论文流水线/阶段3-ILOSTAT/figures/Figure1.tif", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 1, TIFF 600 dpi (RGB, LZW)."),
    dict(id="fig2_png", path="论文流水线/阶段3-ILOSTAT/figures/Figure2.png", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 2, PNG 600 dpi."),
    dict(id="fig2_tif", path="论文流水线/阶段3-ILOSTAT/figures/Figure2.tif", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 2, TIFF 600 dpi (RGB, LZW)."),
    dict(id="fig3_png", path="论文流水线/阶段3-ILOSTAT/figures/Figure3.png", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 3 (cross-country heterogeneity), PNG 600 dpi."),
    dict(id="fig3_tif", path="论文流水线/阶段3-ILOSTAT/figures/Figure3.tif", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 3, TIFF 600 dpi (RGB, LZW)."),
    dict(id="fig4_png", path="论文流水线/阶段3-ILOSTAT/figures/Figure4.png", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 4 (sensitivity forest plots), PNG 600 dpi."),
    dict(id="fig4_tif", path="论文流水线/阶段3-ILOSTAT/figures/Figure4.tif", stage="stage3", category="figure_file", produced_by="figures_script", consumed_by=[], description="Figure 4, TIFF 600 dpi (RGB, LZW)."),
    dict(id="figure_sources_json", path="论文流水线/阶段3-ILOSTAT/figures/figure_sources.json", stage="stage3", category="figure_provenance",
         produced_by="figures_script", consumed_by=[],
         description="Figure provenance: input SHA-256 hashes, software versions, pixel sizes/dpi, fields and plotted values for each figure."),
    dict(id="figure_captions", path="论文流水线/阶段3-ILOSTAT/figures/figure_captions.md", stage="stage3", category="documentation",
         produced_by="authored (stage 3)", consumed_by=[], description="Figure captions (documentation; not generated by make_figures.py)."),
    # ---------------- documentation / logs ----------------
    dict(id="codebook", path="论文流水线/阶段3-ILOSTAT/reproducibility/Codebook_and_algorithms.md", stage="stage3", category="documentation",
         produced_by="task-36; obs_status paragraphs updated in task-40", consumed_by=[], description="Variable dictionary, metadata coding rules, panel-construction algorithms, EX rules, zero handling, statistical-method notes, validation gaps, obs_status resolution summary."),
    dict(id="readme_repro", path="论文流水线/阶段3-ILOSTAT/reproducibility/README_reproducibility.md", stage="stage3", category="documentation",
         produced_by="task-36; step 4b / v0.4 notes added in task-40", consumed_by=[], description="Reproduction steps, dependency versions, expected resources, external-only computations, obs_status sensitivity step."),
    dict(id="data_prep_report", path="论文流水线/阶段2-ILOSTAT/数据准备与口径报告.md", stage="stage2", category="documentation",
         produced_by="authored (stage 2, task-24)", consumed_by=[], description="Stage-2 data preparation and coding report."),
    dict(id="model_plan", path="论文流水线/阶段2-ILOSTAT/模型分析计划.md", stage="stage2", category="documentation",
         produced_by="authored (stage 2)", consumed_by=[], description="Stage-2 model analysis plan."),
    dict(id="model_results_md", path="论文流水线/阶段2-ILOSTAT/模型结果.md", stage="stage2", category="documentation",
         produced_by="authored (stage 2, task-25) from model_json", consumed_by=[], description="Narrative model results derived from 模型结果.json."),
    dict(id="robustness_md", path="论文流水线/阶段2-ILOSTAT/对抗审查与稳健性.md", stage="stage2", category="documentation",
         produced_by="authored (stage 2, task-26)", consumed_by=[], description="Narrative adversarial review and robustness supplement."),
    dict(id="build_log", path="论文流水线/阶段2-ILOSTAT/_build_log.txt", stage="stage2", category="log",
         produced_by="captured stdout of build_stage2.py", consumed_by=[], description="Console capture of build_stage2.py (mixed/UTF-16-like bytes; informational only, not parsed by scripts)."),
    dict(id="model_log", path="论文流水线/阶段2-ILOSTAT/_model_log.txt", stage="stage2", category="log",
         produced_by="captured stdout of model.py", consumed_by=[], description="Console capture of model.py; records 'bootstrap done in 2.0 s' and valid-count 499 for all four bootstraps."),
    dict(id="strobe_record", path="论文流水线/阶段3-ILOSTAT/报告规范清单_STROBE_RECORD.md", stage="stage3", category="documentation",
         produced_by="stage-3 audit (task-35 or equivalent, read-only)", consumed_by=[], description="STROBE + RECORD item-by-item audit that defines the gap this package addresses; not modified."),
    dict(id="manuscript_v03", path="论文流水线/阶段3-ILOSTAT/Manuscript_draft_v0.3.md", stage="stage3", category="downstream_document",
         produced_by="stage-3 writing task-31; not modified by this task", consumed_by=[], description="Historical Manuscript draft v0.3 (preserved unchanged; superseded by manuscript_v04 as canonical; hash recorded to confirm this package did not alter it)."),
    dict(id="traceability", path="论文流水线/阶段3-ILOSTAT/Numbers_traceability.md", stage="stage3", category="documentation",
         produced_by="stage-3 writing task-27", consumed_by=[], description="Number-to-source traceability table for the manuscript."),
    dict(id="adversarial_review", path="论文流水线/阶段3-ILOSTAT/对抗自审.md", stage="stage3", category="documentation",
         produced_by="stage-3 independent reviewer (task-29)", consumed_by=[], description="Independent adversarial review; source of several task-29 recalculated values used in manuscript v0.2/v0.3."),
    dict(id="revision_notes", path="论文流水线/阶段3-ILOSTAT/Revision_notes_v0.2.md", stage="stage3", category="documentation",
         produced_by="stage-3 writing task-31", consumed_by=[], description="Revision notes v0.2; section 4.3 lists reviewer-recomputed values and section 3 attributes them."),
    # ---------------- task-37 / task-38 / task-40 additions: obs_status + v0.4 + review_copy_v04 ----------------
    dict(id="obs_status_script", path="论文流水线/阶段2-ILOSTAT/obs_status敏感性.py", stage="stage2", category="script",
         produced_by="task-37 (stage 2)", consumed_by=[],
         description="Read-only audit of raw obs_status.label flags across the five indicator files and conservative-exclusion sensitivity for H1/A1/A2; reads analysis_dataset.csv + 模型结果.json, writes only obs_status敏感性结果.json. CACHE is a relative path: run from the workspace root."),
    dict(id="obs_status_json", path="论文流水线/阶段2-ILOSTAT/obs_status敏感性结果.json", stage="stage2", category="derived_json",
         produced_by="obs_status_script", consumed_by=["verify_script"],
         description="task-37 results: file-level obs_status inventory, 15 flagged raw rows detail, sample matching (0 in 692/513/503), empty exclusion set, H1/A1/A2 before/after comparisons (delta <= 2.3e-14), derived obs_status column notes."),
    dict(id="obs_status_report", path="论文流水线/阶段2-ILOSTAT/obs_status敏感性分析.md", stage="stage2", category="documentation",
         produced_by="task-37 (stage 2)", consumed_by=[],
         description="Narrative report of the obs_status audit and exclusion sensitivity (15 raw flagged rows, 0 entered the analysis panel, main results unchanged)."),
    dict(id="obs_status_resolution", path="论文流水线/阶段3-ILOSTAT/reproducibility/obs_status_resolution.md", stage="stage3", category="documentation",
         produced_by="this task (task-40)", consumed_by=[],
         description="Reproducibility-package summary of task-37 conclusions and v0.4 synchronisation (15 flagged rows, 0/692, 0/513, 0/503; H1/A1/A2 change <=2.3e-14; derived obs_status columns reflect only entered rate rows and are all blank)."),
    dict(id="manuscript_v04", path="论文流水线/阶段3-ILOSTAT/Manuscript_draft_v0.4.md", stage="stage3", category="downstream_document",
         produced_by="task-38 (stage 3, writer); not modified by this task", consumed_by=[],
         description="CANONICAL manuscript draft v0.4: v0.3 plus obs_status disclosure paragraphs in Methods 2.6 and Limitations only (no data/numbers/tables/figures changed). Hash recorded to confirm this package did not alter it."),
    dict(id="revision_notes_v04", path="论文流水线/阶段3-ILOSTAT/Revision_notes_v0.4.md", stage="stage3", category="documentation",
         produced_by="task-38 (stage 3, writer)", consumed_by=[],
         description="Revision notes v0.4: lists the three v0.3->v0.4 edits (header, Methods 2.6 paragraph, Limitations paragraph) and source verification against task-37."),
    dict(id="v04_docx", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/Manuscript_v0.4_review.docx", stage="stage3", category="review_copy_deliverable",
         produced_by="stage-3 typesetting build (review_copy_v04/build/build_docx.py)", consumed_by=[],
         description="v0.4 review copy, editable DOCX (DRAFT - NOT FOR SUBMISSION)."),
    dict(id="v04_pdf", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/Manuscript_v0.4_review.pdf", stage="stage3", category="review_copy_deliverable",
         produced_by="stage-3 typesetting build (review_copy_v04/build/build_docx.py, export PDF)", consumed_by=[],
         description="v0.4 review copy, PDF (DRAFT - NOT FOR SUBMISSION)."),
    dict(id="v04_typeset_report", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/typeset_report_v04.md", stage="stage3", category="review_copy_deliverable",
         produced_by="stage-3 typesetting task (task-39 or equivalent)", consumed_by=[],
         description="v0.4 typesetting/audit report."),
    dict(id="v04_build_docx", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/build_docx.py", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 DOCX build script (informational; intermediate build artifact)."),
    dict(id="v04_validate_docx", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/validate_docx.py", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 DOCX validation script."),
    dict(id="v04_audit_pdf", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/audit_pdf.py", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 PDF audit script."),
    dict(id="v04_final_metrics_py", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/final_metrics.py", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 final metrics script."),
    dict(id="v04_build_audit_json", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/build_audit.json", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 build audit JSON (intermediate)."),
    dict(id="v04_pdf_audit_json", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/pdf_audit.json", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 PDF audit JSON (intermediate)."),
    dict(id="v04_render_result_json", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/render_result.json", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 render result JSON (intermediate)."),
    dict(id="v04_text_integrity_json", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/text_integrity.json", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 text integrity JSON (intermediate)."),
    dict(id="v04_final_metrics_json", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/final_metrics.json", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 final metrics JSON (intermediate)."),
    dict(id="v04_audit_stdout", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/audit_stdout.txt", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 audit console output (intermediate)."),
    dict(id="v04_validate_stdout", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/validate_stdout.txt", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 validation console output (intermediate)."),
    dict(id="v04_metrics_stdout", path="论文流水线/阶段3-ILOSTAT/review_copy_v04/build/metrics_stdout.txt", stage="stage3", category="review_copy_build", produced_by="stage-3 typesetting build", consumed_by=[], description="v0.4 metrics console output (intermediate)."),
    # ---------------- upstream stage-1 provenance ----------------
    dict(id="stage1_build_script", path="论文流水线/阶段1-ILOSTAT/build_final_counts.py", stage="stage1", category="script",
         produced_by="stage-1 exploration (task-23)", consumed_by=[], description="Stage-1 exploration script that read the cached RT rate files/ilostat_toc.csv and wrote ilostat_feasibility_counts.json; upstream provenance only, not required for stage-2/3 regeneration."),
    dict(id="stage1_counts_json", path="论文流水线/阶段1-ILOSTAT/ilostat_feasibility_counts.json", stage="stage1", category="derived_json",
         produced_by="stage1_build_script", consumed_by=[], description="Stage-1 feasibility counts (upstream context); not an input to build_stage2.py."),
]

STEPS = [
    dict(step="0a", stage="stage2", actor="download_ilostat.py", cwd="any (paths anchored at script directory)",
         command="python -X utf8 论文流水线/阶段2-ILOSTAT/download_ilostat.py",
         inputs=[], outputs=["raw_nb_fatal", "raw_nb_nonfatal", "raw_work", "download_log"],
         notes="Anonymous GET to https://rplumber.ilo.org/data/indicator/?id=<ID>&type=label&format=.csv for the three NB/WORK indicators only; 1 s sleep between requests. Overwrites raw/ files and download_log.json if rerun."),
    dict(step="0b", stage="upstream", actor="upstream round-002 cache (no script archived in this pipeline)",
         command="(file copy / upstream download; not performed by any archived script)",
         inputs=[], outputs=["cache_rt_fatal", "cache_rt_nonfatal", "cache_toc"],
         notes="The two RT rate files and the ILOSTAT TOC were cached by upstream round-002 on 2026-12-18 09:00–09:03 (+08:00). They are required by build_stage2.py at _src/cluster/paper-radar/_cache/. SHA-256 and bytes are pinned in the manifest and counts_stage2.json."),
    dict(step="1", stage="stage2", actor="build_stage2.py", cwd="workspace root (CACHE is a relative path)",
         command="python -X utf8 论文流水线/阶段2-ILOSTAT/build_stage2.py",
         inputs=["raw_nb_fatal", "raw_nb_nonfatal", "raw_work", "cache_rt_fatal", "cache_rt_nonfatal", "cache_toc", "download_log"],
         outputs=["analysis_dataset", "analysis_main_panel", "stage2_pickle", "counts_json", "table_overall", "table_by_coverage", "table_by_year", "table_coverage_year", "table_paired", "table_anomaly"],
         notes="Asserts the base joint panel has exactly 692 rows (line 127). Overwrites its outputs in 阶段2-ILOSTAT/; run only in a disposable copy unless regeneration is intended."),
    dict(step="2", stage="stage2", actor="model.py", cwd="any (paths anchored at script directory)",
         command="python -X utf8 论文流水线/阶段2-ILOSTAT/model.py",
         inputs=["analysis_dataset"], outputs=["model_json"],
         notes="Requires analysis_dataset.csv (asserts 692 rows). Writes 模型结果.json in 阶段2-ILOSTAT/."),
    dict(step="3", stage="stage2", actor="稳健性补充.py", cwd="any (paths anchored at script directory)",
         command="python -X utf8 论文流水线/阶段2-ILOSTAT/稳健性补充.py",
         inputs=["analysis_dataset", "model_json"], outputs=["robustness_json"],
         notes="Requires analysis_dataset.csv and 模型结果.json; writes 稳健性补充结果.json in 阶段2-ILOSTAT/."),
    dict(step="4", stage="stage3", actor="make_figures.py", cwd="any (paths anchored at script directory)",
         command="python -X utf8 论文流水线/阶段3-ILOSTAT/figures/make_figures.py",
         inputs=["model_json", "robustness_json", "counts_json", "analysis_dataset"],
         outputs=["fig1_png", "fig1_tif", "fig2_png", "fig2_tif", "fig3_png", "fig3_tif", "fig4_png", "fig4_tif", "figure_sources_json"],
         notes="600 dpi PNG + TIFF (LZW). figure_sources.json records the SHA-256 of its four stage-2 inputs and the plotted values."),
    dict(step="4b", stage="stage2", actor="obs_status敏感性.py", cwd="workspace root (CACHE is a relative path)",
         command="python -X utf8 论文流水线/阶段2-ILOSTAT/obs_status敏感性.py",
         inputs=["raw_nb_fatal", "raw_nb_nonfatal", "raw_work", "cache_rt_fatal", "cache_rt_nonfatal", "analysis_dataset", "model_json"], outputs=["obs_status_json"],
         notes="task-37 obs_status audit: 15 raw flagged rows, 0 in 692/513/503, conservative exclusion set empty, H1/A1/A2 deltas <=2.3e-14. Writes only obs_status敏感性结果.json (约数秒); does not modify analysis_dataset.csv or model outputs."),
    dict(step="5", stage="stage3", actor="verify_reproducibility.py (read-only)", cwd="any (paths anchored at script directory)",
         command="python -X utf8 论文流水线/阶段3-ILOSTAT/reproducibility/verify_reproducibility.py",
         inputs=["Data_and_code_manifest.json"], outputs=[],
         notes="Verifies file bytes/SHA-256 against the manifest, recorded hashes, key counts and obs_status sensitivity JSON; writes nothing."),
    dict(step="6", stage="stage3", actor="build_manifest.py", cwd="any (paths anchored at script directory)",
         command="python -X utf8 论文流水线/阶段3-ILOSTAT/reproducibility/build_manifest.py",
         inputs=[e["id"] for e in ENTRIES], outputs=["Data_and_code_manifest.json"],
         notes="Recomputes bytes/SHA-256 and rewrites Data_and_code_manifest.json. Must be rerun after any listed file is edited."),
]

EXTERNAL_ONLY = [
    dict(item="Stage-3 reviewer recalculations reported as task-29 in manuscript v0.2/v0.3",
         details=[
             "Country-mean Pearson r 95% CI (−0.33 to 0.23): Fisher z with r=−0.054315, n=50.",
             "Leave-one-country-out Pearson r range (−0.113 to +0.038).",
             "Year-weighted Pearson r (+0.165).",
             "Pearson r among countries with ≥5 years (+0.232, p=0.202; n=32) and ≥10 years (+0.300, p=0.164; n=23).",
             "Within-country demeaned country-year log-ratio Pearson r (+0.327, p=5.7e-14).",
             "Adjusted R² for country indicators (k=50, n=503): 0.299 fatal, 0.591 non-fatal, 0.457 log RoR, derived from H3 unadjusted R².",
             "HA-corrected extreme summaries (fatal ratio 241 Portugal 2024; RoR 114.6; 14 HA rows median 21; 11/14 RoR>1; raw-positive max fatal ratio 60 Azerbaijan 2007).",
             "Additional paired-sample descriptives in v0.2 (e.g. paired non-fatal median/IQR 2.40 (1.74–3.04), 17/503 non-fatal ratio<1, country series-length counts 1–4 years for 18/50 countries)."
         ],
         archived_script="Not found in 阶段1/阶段2 scripts, figures/make_figures.py, or _src (searched 2026-12-18). Values are documented in 对抗自审.md and Revision_notes_v0.2.md §4.3 as reviewer-recomputed and writer-reverified from analysis_dataset.csv; this package did not recompute or alter them."),
    dict(item="Stage-3 figure-internal computations (archived)",
         details=["figures/make_figures.py computes country geometric means and correlation checks directly from analysis_dataset.csv and asserts agreement with H3_country_heterogeneity in 模型结果.json (lines 98–103, 615–616, 663–664). These are archived in the script, not external."],
         archived_script="论文流水线/阶段3-ILOSTAT/figures/make_figures.py"),
]

NOT_PERFORMED = [
    "No independent validity validation of the metadata coding dictionary or anomaly screening algorithm: no second independent coder, no double-coding, no Cohen's kappa / agreement rate, no adjudication, no external/ILOSTAT official classification cross-walk. The sex-note identity check is an internal exact-string check, not validation.",
    "No confirmation of the root causes of EX1–EX4 with ILOSTAT or national sources; rules were specified after data inspection and were not pre-registered.",
    "No external employment/labour-force denominator was downloaded to cross-validate INJ_WORK; only INJ_WORK_SEX_MIG_NB_A was used for reconciliation.",
    "No duplicate/range/unit validation is implemented as a generic automated gate in build_stage2.py; see Codebook §9 for what the read-only check in verify_reproducibility.py observed.",
    "The manuscript, raw files, stage-2 outputs and figures were not modified by this task; only files under 阶段3-ILOSTAT/reproducibility/ were written.",
]


def main() -> None:
    files = []
    total_bytes = 0
    for e in ENTRIES:
        p = ROOT / e["path"]
        if not p.is_file():
            raise FileNotFoundError(f"manifest entry missing on disk: {e['path']}")
        b = p.stat().st_size
        total_bytes += b
        rec = dict(e)
        rec["bytes"] = b
        rec["sha256"] = sha256(p)
        files.append(rec)
    manifest = {
        "meta": {
            "name": "ILOSTAT fatal vs non-fatal occupational injury sex-ratio analysis — data and code manifest",
            "task": "task-36 (RECORD 6.1 / 6.2 / 7.1 / 12.2 / 22.1 supporting material); task-40 sync of task-37 obs_status resolution and manuscript v0.4 / review_copy_v04",
            "canonical_manuscript": "论文流水线/阶段3-ILOSTAT/Manuscript_draft_v0.4.md (manuscript_v04); Manuscript_draft_v0.3.md is retained as historical manuscript_v03",
            "obs_status_resolution": "15 raw obs_status flagged rows across five indicator files; 0 rows in base 692, main 513 or paired 503; exclusion set empty; H1/A1/A2 change <=2.3e-14; derived obs_status_* columns all blank and reflect only entered rate-file rows (see obs_status_resolution.md and obs_status_json)",
            "generated_at": datetime.now(TZ).isoformat(timespec="seconds"),
            "workspace_root_definition": "Paths are relative to the MyAIWork workspace root (the parent of 论文流水线/). Forward slashes are used. The manifest is location-independent.",
            "hash_algorithm": "SHA-256 over the exact bytes of the file on disk",
            "n_files": len(files),
            "total_bytes_listed": total_bytes,
            "not_listed": [
                "Data_and_code_manifest.json itself (self-referential hash)",
                "verification_log.md (written after the manifest; its content references the manifest SHA-256)",
                "scratch/exploration files: 阶段2 _*.py, _reconcile_base.csv, _stage2_j.pkl is listed, _FATL_tagged.csv/_NFTL_tagged.csv/_joint_panel_mf*.csv, historical review_copy/, review_copy_v03/, _cache_record/",
                "review_copy_v04/build/pages/*.png (22 rendered page images, intermediate build artifacts; the DOCX/PDF deliverables, typeset report and non-page build scripts/audits are listed)",
                "obs_status_resolution.md and the three task-37 obs_status files ARE listed; the task-37 script and report were added 2026-12-18 under task-40"
                "raw CSVs are listed by bytes and SHA-256 only; they are NOT copied into this package"
            ],
            "principles": [
                "Only explicit terms in ILOSTAT free-text notes are coded; missing terms stay Unspecified/unspecified and are never inferred.",
                "Published official rates (RT files) are the outcomes; count/denominator (NB/WORK) files are used only for reconciliation, anomaly review and flagging.",
                "All analyses are unweighted; country-year is the unit (country-cluster SE and country bootstrap account for within-country correlation, not population weighting).",
                "This package documents existing frozen scripts and outputs read-only; it does not rerun them or alter any output outside its own directory.",
                "Canonical manuscript = v0.4 (v0.3 retained as historical). obs_status raw flags: 15 rows, none entered 692/513/503; derived obs_status columns reflect only entered rate rows and are all blank; exclusion sensitivity is identical to the main analysis (<=2.3e-14)."
            ],
        },
        "software_versions_recorded": {
            "python": "3.14.7",
            "pandas": "3.1.1",
            "numpy": "2.5.3",
            "scipy": "1.18.1",
            "statsmodels": "0.15.0",
            "matplotlib": "3.11.2",
            "Pillow": "12.3.0",
            "source": "versions printed for this environment on 2026-12-18; figure_sources.json meta.software records Python 3.14.7 / matplotlib 3.11.2 / numpy 2.5.3 / pandas 3.1.1 / Pillow 12.3.0; model/robustness meta record Python 3.14, numpy, pandas, scipy, statsmodels"
        },
        "files": files,
        "generation_workflow": STEPS,
        "external_only_computations": EXTERNAL_ONLY,
        "not_performed_or_out_of_scope": NOT_PERFORMED,
    }
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {OUT.name}: {len(files)} files, {total_bytes} bytes listed, {OUT.stat().st_size} bytes JSON")


if __name__ == "__main__":
    main()
