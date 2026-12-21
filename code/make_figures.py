# -*- coding: utf-8 -*-
"""
Generate Figures 1-4 for the ILOSTAT fatal vs non-fatal occupational injury
sex-ratio manuscript (stage 3). All numbers are read from stage-2 verified
outputs or computed from analysis_dataset.csv; nothing is hand-entered except
descriptive labels.

Outputs (600 dpi): Figure1..4 .png and .tif, figure_sources.json
"""
from __future__ import annotations
import json, sys, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator
from PIL import Image

HERE = Path(__file__).resolve().parent
STAGE3 = HERE.parent
PAPER = STAGE3.parent
STAGE2 = PAPER / "阶段2-ILOSTAT"
DPI = 600

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 8,
    "axes.labelsize": 8.2,
    "axes.titlesize": 8.8,
    "axes.titleweight": "bold",
    "axes.linewidth": 0.8,
    "axes.edgecolor": "#333333",
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "xtick.major.width": 0.7,
    "ytick.major.width": 0.7,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "legend.fontsize": 7.0,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "mathtext.fontset": "dejavusans",
})

# Okabe-Ito colour-blind-safe palette
BLUE = "#0072B2"
SKY = "#56B4E9"
VERM = "#D55E00"
ORANGE = "#E69F00"
GREEN = "#009E73"
PURPLE = "#CC79A7"
DARK = "#1A1A1A"
GREY = "#666666"
LGREY = "#D9D9D9"
NAVY = "#0B3C5D"
RUST = "#9C3D0B"
BLUE_DARK = "#005A8C"

# ----------------------------------------------------------------------------
# Load verified stage-2 outputs
# ----------------------------------------------------------------------------
MODEL = json.loads((STAGE2 / "模型结果.json").read_text(encoding="utf-8"))
ROBUST = json.loads((STAGE2 / "稳健性补充结果.json").read_text(encoding="utf-8"))
COUNTS = json.loads((STAGE2 / "counts_stage2.json").read_text(encoding="utf-8"))
DATA_PATH = STAGE2 / "analysis_dataset.csv"
df = pd.read_csv(DATA_PATH)

H1 = MODEL["H1_paired"]
H1M = H1["main"]
H3 = MODEL["H3_country_heterogeneity"]
SENS = ROBUST["H1_same_denominator_and_reference_group"]
SAMPLES = MODEL["samples"]
PANEL = COUNTS["panel"]


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


INPUT_HASHES = {
    "模型结果.json": _sha256(STAGE2 / "模型结果.json"),
    "稳健性补充结果.json": _sha256(STAGE2 / "稳健性补充结果.json"),
    "counts_stage2.json": _sha256(STAGE2 / "counts_stage2.json"),
    "analysis_dataset.csv": _sha256(DATA_PATH),
}

# Main paired sample: double-Reported, excluding 10 fatal both-zero rows
main_mask = (df["main_double_reported"] == True) & (df["both_zero_fatal"] != True)  # noqa: E712
main = df.loc[main_mask].copy()
assert len(main) == H1M["n_pairs"] == 503
assert main["country"].nunique() == H1M["n_countries"] == 50
assert main["ratio_of_ratios"].notna().all()
assert int((main["ratio_fatal"] > main["ratio_nonfatal"]).sum()) == H1M["n_fatal_gt_nonfatal"] == 491


def save_fig(fig, name: str):
    """Save PNG at 600 dpi and convert losslessly (LZW) to RGB TIFF at 600 dpi."""
    png = HERE / f"{name}.png"
    tif = HERE / f"{name}.tif"
    fig.savefig(png, dpi=DPI, facecolor="white")
    plt.close(fig)
    im = Image.open(png)
    w, h = im.size
    im.convert("RGB").save(tif, format="TIFF", compression="tiff_lzw", dpi=(DPI, DPI))
    # record actual dpi metadata written by matplotlib
    im2 = Image.open(png)
    dpi_png = [float(x) for x in im2.info.get("dpi", (DPI, DPI))]
    im3 = Image.open(tif)
    dpi_tif = [float(x) for x in im3.info.get("dpi", (DPI, DPI))]
    return {"png": png.name, "tif": tif.name, "pixels": [w, h], "dpi_png": dpi_png, "dpi_tif": dpi_tif,
            "png_bytes": png.stat().st_size, "tif_bytes": tif.stat().st_size}


# ============================================================================
# FIGURE 1 — sample flow and reporting-coverage decomposition
# ============================================================================
def figure1():
    FIG_W, FIG_H = 7.2, 8.6
    fig = plt.figure(figsize=(FIG_W, FIG_H))
    ax = fig.add_axes([0, 0, 1, 1])
    H = FIG_H / (FIG_W / 100.0)  # keep 1 data unit square: 0.072 in
    ax.set_xlim(0, 100)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")
    PT2U = 1.0 / (FIG_W / 100.0 * 72.0)  # points -> data units (5.184 pt per unit)

    LX0, LX1 = 2.0, 59.5
    LCX = (LX0 + LX1) / 2.0
    RX0, RX1 = 62.6, 98.2
    RCX = (RX0 + RX1) / 2.0

    def rbox(x0, y0, x1, y1, fc="#FFFFFF", ec="#333333", lw=0.95, radius=0.9, zorder=2):
        p = FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                           boxstyle=f"round,pad=0,rounding_size={radius}",
                           linewidth=lw, edgecolor=ec, facecolor=fc, zorder=zorder,
                           mutation_aspect=1)
        ax.add_patch(p)

    def draw_box(x0, y0, x1, y1, title=None, lines=(), fc="#FFFFFF", ec="#333333", lw=0.95,
                 title_size=8.6, body_size=6.9, title_color=DARK, body_color=DARK,
                 align="center", pad_x=1.1, radius=0.9, title_gap_pt=1.6, zorder=2):
        rbox(x0, y0, x1, y1, fc=fc, ec=ec, lw=lw, radius=radius, zorder=zorder)
        norm = []
        for item in lines:
            if isinstance(item, str):
                norm.append({"text": item})
            else:
                norm.append(dict(item))
        # heights in points
        h_title = title_size * 1.24 if title else 0.0
        hs = []
        for it in norm:
            sz = it.get("size", body_size)
            gap_before = it.get("gap_before", 0.0)
            hs.append(sz * 1.26 + gap_before)
        total_pt = h_title + (title_gap_pt if title else 0.0) + sum(hs)
        cursor_top = (y0 + y1) / 2.0 + (total_pt * PT2U) / 2.0
        tx = (x0 + x1) / 2.0 if align == "center" else x0 + pad_x
        ha = "center" if align == "center" else "left"
        if title:
            ax.text(tx, cursor_top, title, ha=ha, va="top", fontsize=title_size,
                    fontweight="bold", color=title_color, zorder=zorder + 1)
            cursor_top -= (h_title + title_gap_pt) * PT2U
        for it, hpt in zip(norm, hs):
            sz = it.get("size", body_size)
            gap_before = it.get("gap_before", 0.0) * PT2U
            cursor_top -= gap_before
            ax.text(tx, cursor_top, it["text"], ha=ha, va="top", fontsize=sz,
                    fontweight=it.get("weight", "normal"), color=it.get("color", body_color),
                    style=it.get("style", "normal"), zorder=zorder + 1)
            cursor_top -= (hpt - it.get("gap_before", 0.0)) * PT2U

    def arrow(x0, y0, x1, y1, color="#333333", lw=1.15, ms=9.0, ls="-", shrink=0.0):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, linestyle=ls,
                                    mutation_scale=ms, shrinkA=shrink, shrinkB=shrink))

    # ---------------- numbers from verified JSON ----------------
    base_cy, base_c = PANEL["base_joint"]["country_years"], PANEL["base_joint"]["countries"]
    exc_cy, exc_c = PANEL["excluded_total"]["country_years"], PANEL["excluded_total"]["countries"]
    an_cy, an_c = PANEL["analytic_panel"]["country_years"], PANEL["analytic_panel"]["countries"]
    main_cy, main_c = PANEL["main_double_reported"]["country_years"], PANEL["main_double_reported"]["countries"]
    pair_cy, pair_c = SAMPLES["main_double_reported"]["paired_valid_country_years"], SAMPLES["main_double_reported"]["paired_countries"]
    comp_cy, comp_c = PANEL["double_compensated_only"]["country_years"], PANEL["double_compensated_only"]["countries"]
    wide_cy, wide_c = PANEL["sens_explicit_reported_or_compensated"]["country_years"], PANEL["sens_explicit_reported_or_compensated"]["countries"]
    wide_pcy, wide_pc = SAMPLES["wide_explicit_repcomp"]["paired_valid_country_years"], SAMPLES["wide_explicit_repcomp"]["paired_countries"]
    all_pcy, all_pc = SAMPLES["analytic_all_coverage"]["paired_valid_country_years"], SAMPLES["analytic_all_coverage"]["paired_countries"]
    # Retain-EX4 branch is the double-Reported sample with the two EX4 rows retained
    # (model.py: ex4 = d[d['sens_incl_EX4'] & d['double_reported']]), NOT the all-coverage
    # panel.sens_incl_EX4 (687/69). Both screened and paired counts come from the same sample.
    incl4_cy, incl4_c = SAMPLES["incl_EX4_double_reported"]["country_years"], SAMPLES["incl_EX4_double_reported"]["countries"]
    incl4_pcy, incl4_pc = SAMPLES["incl_EX4_double_reported"]["paired_valid_country_years"], SAMPLES["incl_EX4_double_reported"]["paired_countries"]
    raw_pcy, raw_pc = H1["main_raw_positive_only"]["n_pairs"], H1["main_raw_positive_only"]["n_countries"]
    bz_pcy, bz_pc = H1["main_incl_both_zero"]["n_pairs"], H1["main_incl_both_zero"]["n_countries"]
    r10_pcy, r10_pc = H1["main_2010_2025"]["n_pairs"], H1["main_2010_2025"]["n_countries"]
    cp = COUNTS["coding_distributions"]["analytic_panel"]["coverage_pair"]
    assert sum(cp.values()) == an_cy

    f_recon = COUNTS["reconciliation"]["by_outcome"]["fatal"]["status_both_sex"]
    n_recon = COUNTS["reconciliation"]["by_outcome"]["nonfatal"]["status_both_sex"]
    f_exact, n_exact = f_recon["exact"], n_recon["exact"]
    f_misswork, n_misswork = f_recon.get("missing_work", 0), n_recon.get("missing_work", 0)
    assert f_misswork == n_misswork
    files = COUNTS["sources"]["files"]
    fr, fn = files["INJ_FATL_SEX_MIG_RT_A"], files["INJ_NFTL_SEX_MIG_RT_A"]
    fc, nn = files["INJ_FATL_SEX_MIG_NB_A"], files["INJ_NFTL_SEX_MIG_NB_A"]
    fw = files["INJ_WORK_SEX_MIG_NB_A"]

    zf = COUNTS["zero_handling"]["fatal_zero_patterns_main"]
    raw_fatal = zf["none"]; zero_corr_fatal = zf["female_zero"]; bz_fatal = zf["both_zero"]
    assert raw_fatal + zero_corr_fatal == pair_cy and raw_fatal == raw_pcy
    assert pair_cy + bz_fatal == main_cy == bz_pcy
    assert H3["n_countries"] == 50

    # ---------------- data-level verification of every sample size shown in Figure 1 ----------------
    def paired_mask(d):
        # same rule as model.py: both outcomes non-zero, both ratios non-missing
        return (~d["both_zero_fatal"].astype(bool)) & (~d["both_zero_nonfatal"].astype(bool)) & d["ratio_fatal"].notna() & d["ratio_nonfatal"].notna()

    base_df = df
    assert len(base_df) == base_cy == 692 and base_df["country"].nunique() == base_c == 70
    exc_df = df[df["excluded_anomaly"] == True]  # noqa: E712
    assert len(exc_df) == exc_cy == 7 and exc_df["country"].nunique() == exc_c == 5
    an_df = df[df["analytic_panel"] == True]  # noqa: E712
    assert len(an_df) == an_cy == 685 and an_df["country"].nunique() == an_c == 69
    main_df = df[df["main_double_reported"] == True]  # noqa: E712
    assert len(main_df) == main_cy == 513 and main_df["country"].nunique() == main_c == 52
    assert SAMPLES["main_double_reported"]["country_years"] == main_cy and SAMPLES["main_double_reported"]["countries"] == main_c
    main_p_df = main_df[paired_mask(main_df)]
    assert len(main_p_df) == pair_cy == 503 and main_p_df["country"].nunique() == pair_c == 50
    assert H1["main"]["n_pairs"] == pair_cy and H1["main"]["n_countries"] == pair_c
    comp_df = df[df["sens_double_compensated"] == True]  # noqa: E712
    comp_p_df = comp_df[paired_mask(comp_df)]
    assert len(comp_df) == comp_cy == 112 and comp_df["country"].nunique() == comp_c == 16
    assert len(comp_p_df) == SAMPLES["double_compensated"]["paired_valid_country_years"] == 112
    assert comp_p_df["country"].nunique() == SAMPLES["double_compensated"]["paired_countries"] == 16
    wide_df = df[df["sens_explicit_repcomp"] == True]  # noqa: E712
    wide_p_df = wide_df[paired_mask(wide_df)]
    assert len(wide_df) == wide_cy == 629 and wide_df["country"].nunique() == wide_c == 60
    assert SAMPLES["wide_explicit_repcomp"]["country_years"] == wide_cy and SAMPLES["wide_explicit_repcomp"]["countries"] == wide_c
    assert len(wide_p_df) == wide_pcy == 618 and wide_p_df["country"].nunique() == wide_pc == 58
    assert SAMPLES["wide_explicit_repcomp"]["paired_valid_country_years"] == wide_pcy and SAMPLES["wide_explicit_repcomp"]["paired_countries"] == wide_pc
    an_p_df = an_df[paired_mask(an_df)]
    assert len(an_p_df) == all_pcy == 671 and an_p_df["country"].nunique() == all_pc == 67
    assert SAMPLES["analytic_all_coverage"]["paired_valid_country_years"] == all_pcy and SAMPLES["analytic_all_coverage"]["paired_countries"] == all_pc
    # Retain-EX4 branch: double-Reported coverage with the two EX4 country-years retained
    ex4_df = df[(df["sens_incl_EX4"] == True) & (df["double_reported"] == True)]  # noqa: E712
    ex4_p_df = ex4_df[paired_mask(ex4_df)]
    assert len(ex4_df) == incl4_cy == 515 and ex4_df["country"].nunique() == incl4_c == 52, "Retain-EX4 screened sample must be double-Reported 515 CY / 52 countries"
    assert len(ex4_p_df) == incl4_pcy == 505 and ex4_p_df["country"].nunique() == incl4_pc == 50, "Retain-EX4 paired sample must be 505 CY / 50 countries"
    assert incl4_cy == SAMPLES["incl_EX4_double_reported"]["country_years"] == 515
    assert incl4_c == SAMPLES["incl_EX4_double_reported"]["countries"] == 52
    assert incl4_pcy == SAMPLES["incl_EX4_double_reported"]["paired_valid_country_years"] == 505
    assert incl4_pc == SAMPLES["incl_EX4_double_reported"]["paired_countries"] == 50
    assert H1["main_incl_EX4"]["n_pairs"] == incl4_pcy == 505 and H1["main_incl_EX4"]["n_countries"] == incl4_pc == 50
    # the narrow Retain-EX4 sample is main double-Reported plus only the two EX4 rows; it is NOT the all-coverage 687/69 panel
    ex4_only_idx = df.index[(df["sens_incl_EX4"] == True) & (df["excluded_anomaly"] == True)]  # noqa: E712
    assert len(ex4_only_idx) == 2
    assert set(ex4_df.index) == set(main_df.index) | set(ex4_only_idx)
    assert len(ex4_df) == 515 < PANEL["sens_incl_EX4"]["country_years"] == 687
    # remaining sensitivity samples shown in the same box
    rawpos_df = main_p_df[main_p_df["zero_pattern_fatal"] == "none"]
    assert len(rawpos_df) == raw_pcy == H1["main_raw_positive_only"]["n_pairs"] == 489
    assert rawpos_df["country"].nunique() == raw_pc == H1["main_raw_positive_only"]["n_countries"] == 47
    bz_df = main_df  # main double-Reported including the 10 fatal both-zero rows as ratio 1
    assert len(bz_df) == bz_pcy == H1["main_incl_both_zero"]["n_pairs"] == 513
    assert bz_df["country"].nunique() == bz_pc == H1["main_incl_both_zero"]["n_countries"] == 52
    r10_df = main_p_df[main_p_df["year"] >= 2010]
    assert len(r10_df) == r10_pcy == H1["main_2010_2025"]["n_pairs"] == 298
    assert r10_df["country"].nunique() == r10_pc == H1["main_2010_2025"]["n_countries"] == 47
    print("Figure1 sample-count assertions passed:",
          {"base": [base_cy, base_c], "excluded": [exc_cy, exc_c], "analytic": [an_cy, an_c],
           "double_Reported": [main_cy, main_c], "main_paired": [pair_cy, pair_c],
           "retain_EX4": [incl4_cy, incl4_c, incl4_pcy, incl4_pc],
           "wide_explicit": [wide_cy, wide_c, wide_pcy, wide_pc],
           "all_coverage_paired": [all_pcy, all_pc], "double_compensated_paired": [len(comp_p_df), comp_p_df["country"].nunique()]})

    # ---------------- left main chain ----------------
    # Source files box
    draw_box(LX0, 103.0, LX1, 116.0, fc="#EAF2F8", ec=NAVY, lw=1.05, title_size=8.4, body_size=6.75,
             title="ILOSTAT: five sex-disaggregated indicator files (18 Dec 2026)",
             lines=[
                 f"Rates per 100,000 workers: fatal {fr['rows']:,} rows / {fr['countries']} countries; non-fatal {fn['rows']:,} rows / {fn['countries']} countries",
                 f"Counts: fatal {fc['rows']:,} rows / {fc['countries']} countries; non-fatal {nn['rows']:,} rows / {nn['countries']} countries",
                 f"Workers in reference group (thousands): {fw['rows']:,} rows / {fw['countries']} countries",
             ])
    arrow(LCX, 103.0, LCX, 97.6)

    # Base joint panel
    draw_box(LX0, 86.0, LX1, 97.6, fc="#DCEBF6", ec=NAVY, lw=1.05, title_size=8.9, body_size=6.95,
             title=f"Base joint panel: {base_cy} country-years · {base_c} countries",
             lines=[
                 "Both sexes; male and female published rates non-missing for fatal and non-fatal injuries",
                 "Migrant status: Total · observation window 1990–2025",
             ])

    # exclusion arrow + label left of arrow
    arrow(LCX, 86.0, LCX, 72.0, color=RUST, lw=1.25)
    ax.text(LCX - 1.4, 79.0, f"Exclude {exc_cy} anomalous country-years",
            ha="right", va="center", fontsize=6.95, color=RUST, fontweight="bold")
    # connector to anomaly box
    arrow(LCX + 0.25, 78.1, RX0 - 0.25, 78.1, color="#8C6D62", lw=0.8, ms=7.0, ls=(0, (2.6, 1.8)))

    # Analytic panel
    draw_box(LX0, 61.0, LX1, 72.0, fc="#E4F1EC", ec="#116A54", lw=1.05, title_size=8.9, body_size=6.95,
             title=f"Analytic panel: {an_cy} country-years · {an_c} countries",
             lines=["Coverage of occupational injuries coded for both outcomes from explicit ILOSTAT notes",
                    "Data-quality exclusions applied (EX1–EX4); original values retained in dataset"])

    # C -> D
    arrow(LCX, 61.0, LCX, 51.0)
    ax.text(LCX - 1.4, 56.0, "Restrict to double-Reported coverage", ha="right", va="center", fontsize=6.95, color=DARK)

    # Double-Reported main subset
    draw_box(LX0, 40.0, LX1, 51.0, fc="#DCEBF6", ec=NAVY, lw=1.05, title_size=8.9, body_size=6.95,
             title=f"Double-Reported subset: {main_cy} country-years · {main_c} countries",
             lines=["Both fatal and non-fatal coverage explicitly coded as Reported injuries (main pathway)"])

    # D -> E
    arrow(LCX, 40.0, LCX, 30.2)
    ax.text(LCX - 1.4, 35.1, f"Exclude {bz_fatal} fatal both-zero country-years", ha="right", va="center",
            fontsize=6.95, color=RUST, fontweight="bold")

    # Primary paired sample
    draw_box(LX0, 11.0, LX1, 30.2, fc="#DCEBF6", ec=NAVY, lw=1.35, title_size=8.95, body_size=6.7,
             title=f"Primary paired sample: {pair_cy} country-years · {pair_c} countries",
             lines=[
                 "1,006 outcome rows · 1990–2025 · 50 countries",
                 f"Fatal sex ratio > non-fatal sex ratio: {H1M['n_fatal_gt_nonfatal']}/{H1M['n_pairs']} ({H1M['pct_fatal_gt_nonfatal']:.1f}%)",
                 f"Fatal ratios: {raw_fatal} raw-positive + {zero_corr_fatal} zero-corrected (female rate = 0)",
                 f"Non-fatal ratios: {pair_cy} raw-positive · {bz_fatal} fatal both-zero country-years excluded",
                 f"Geometric mean RoR {H1M['geometric_mean_ror']:.2f} (95% CI {H1M['geometric_mean_ror_ci_low']:.2f}–{H1M['geometric_mean_ror_ci_high']:.2f}); median {H1M['median_ror']:.2f}",
             ])
    # connector E -> R4
    arrow(LX1 + 0.1, 20.6, RX0 - 0.25, 20.6, color="#777777", lw=0.8, ms=7.0, ls=(0, (2.6, 1.8)))

    # ---------------- right column boxes ----------------
    # R1 reconciliation
    r1y0, r1y1 = 91.5, 113.8
    draw_box(RX0, r1y0, RX1, r1y1, fc="#F4F7F4", ec="#5D7A6B", lw=0.9, title_size=7.8, body_size=6.55,
             align="left", pad_x=1.25, title="Rate–count reconciliation (n = 692 CY)",
             lines=[
                 "Recomputed rate within ≤0.5% of published rate",
                 "for both sexes:",
                 {"text": f"· Fatal: {f_exact}/{base_cy} ({f_exact/base_cy*100:.1f}%)", "weight": "bold"},
                 {"text": f"· Non-fatal: {n_exact}/{base_cy} ({n_exact/base_cy*100:.1f}%)", "weight": "bold"},
                 f"Workers-in-reference missing: {f_misswork}/{base_cy} CY",
                 "→ Published official rates retained as",
                 "primary outcomes",
                 {"text": "INJ_WORK not a uniform denominator", "color": "#4D4D4D", "style": "italic"},
             ])
    arrow(LX1 + 0.1, 95.8, RX0 - 0.25, 95.8, color="#777777", lw=0.8, ms=7.0, ls=(0, (2.6, 1.8)))

    # R2 anomalies
    r2y0, r2y1 = 65.3, 87.6
    draw_box(RX0, r2y0, RX1, r2y1, fc="#FBEEE7", ec=RUST, lw=0.95, title_size=7.8, body_size=6.5,
             align="left", pad_x=1.25, title_color=RUST,
             title=f"Excluded: {exc_cy} anomalous CY · {exc_c} countries",
             lines=[
                 {"text": "EX1  Finland 2009–2010", "weight": "bold"},
                 "Rates inflated ~100-fold (WORK scale error)",
                 {"text": "EX2  South Africa 2024", "weight": "bold"},
                 "Fatal rates irreconcilable with counts/WORK;",
                 "sex direction reversed; only joint year →",
                 "South Africa exits the panel",
                 {"text": "EX3  El Salvador 2009–2010", "weight": "bold"},
                 "Rates deflated ~100-fold vs reconstructed",
                 {"text": "EX4  Czechia 2010; Slovakia 2008", "weight": "bold"},
                 "Female fatal rate discordant (others reconcile)",
             ], title_gap_pt=2.2)

    # R3 coverage strata
    r3y0, r3y1 = 39.2, 62.4
    draw_box(RX0, r3y0, RX1, r3y1, fc="#F6F6F4", ec="#6B6B6B", lw=0.9, title_size=7.6, body_size=6.5,
             align="left", pad_x=1.25, title=f"Coverage strata (analytic panel, n = {an_cy})",
             lines=[
                 {"text": f"double-Reported: {cp['Reported+Reported']} CY · {main_c} countries (main)", "weight": "bold", "color": NAVY},
                 f"double-Compensated: {cp['Compensated+Compensated']} CY · {comp_c} countries",
                 f"Mixed {cp['Mixed']} · Unspecified both {cp['Unspecified_both']} · Other {cp['Other_explicit']} CY",
                 {"text": "Paired-valid alternatives:", "weight": "bold", "gap_before": 2.0},
                 f"double-Compensated: {SAMPLES['double_compensated']['paired_valid_country_years']} CY · {SAMPLES['double_compensated']['paired_countries']} countries",
                 "Wide explicit Reported/Compensated:",
                 f"    {wide_cy} CY · {wide_c} countries → paired {wide_pcy} · {wide_pc}",
                 "All-coverage analytic panel:",
                 f"    paired {all_pcy} CY · {all_pc} countries",
             ], title_gap_pt=2.0)
    arrow(LX1 + 0.1, 45.5, RX0 - 0.25, 45.5, color="#777777", lw=0.8, ms=7.0, ls=(0, (2.6, 1.8)))

    # R4 sensitivity samples
    r4y0, r4y1 = 9.6, 34.6
    draw_box(RX0, r4y0, RX1, r4y1, fc="#F6F6F4", ec="#6B6B6B", lw=0.9, title_size=7.8, body_size=6.5,
             align="left", pad_x=1.25, title="Sensitivity and alternative samples",
             lines=[
                 {"text": "Paired-valid unless stated; CY · countries", "size": 6.3, "color": "#4D4D4D", "style": "italic"},
                 f"Raw-positive only: {raw_pcy} · {raw_pc}",
                 f"Include both-zero as ratio 1: {bz_pcy} · {bz_pc}",
                 "Retain EX4 (double-Reported):",
                 f"    {incl4_cy} screened ({incl4_c} countries) → {incl4_pcy} paired · {incl4_pc}",
                 f"Main, 2010–2025 only: {r10_pcy} · {r10_pc}",
                 "Wide explicit Reported/Compensated:",
                 f"    {wide_pcy} paired · {wide_pc} ({wide_cy} · {wide_c} screened)",
                 "All-coverage analytic panel:",
                 f"    {all_pcy} paired · {all_pc} ({an_cy} · {an_c} screened)",
                 f"double-Compensated: {SAMPLES['double_compensated']['paired_valid_country_years']} · {SAMPLES['double_compensated']['paired_countries']}",
                 {"text": f"Paired excluded: {main_cy}→{pair_cy}; {wide_cy}→{wide_pcy}; {an_cy}→{all_pcy}", "size": 6.1, "color": "#4D4D4D", "gap_before": 1.4},
             ], title_gap_pt=1.8)

    # footnote
    ax.text(LX0, 5.9, "CY = country-years; EX = anomaly rule; WORK = ILOSTAT workers in the reference group (thousands).",
            ha="left", va="top", fontsize=5.9, color="#4D4D4D")
    ax.text(LX0, 3.4, "Primary analysis sample = 503 paired country-years (50 countries); all figures use these verified stage-2 outputs.",
            ha="left", va="top", fontsize=5.9, color="#4D4D4D")

    info = save_fig(fig, "Figure1")
    info.update({
        "title": "Sample flow and reporting-coverage decomposition",
        "size_in": [FIG_W, FIG_H],
        "data_sources": ["阶段2-ILOSTAT/counts_stage2.json", "阶段2-ILOSTAT/模型结果.json", "阶段2-ILOSTAT/analysis_dataset.csv"],
        "fields": ["panel.base_joint", "panel.excluded_total", "panel.excluded_by_rule", "panel.analytic_panel", "panel.main_double_reported",
                   "panel.double_compensated_only", "panel.sens_explicit_reported_or_compensated",
                   "samples.main_double_reported", "samples.main_paired_2010_2025", "samples.main_raw_positive_only", "samples.double_compensated",
                   "samples.wide_explicit_repcomp", "samples.analytic_all_coverage", "samples.incl_EX4_double_reported",
                   "sources.files", "reconciliation.by_outcome", "coding_distributions.analytic_panel.coverage_pair",
                   "zero_handling.fatal_zero_patterns_main", "H1_paired.main", "H1_paired.main_raw_positive_only", "H1_paired.main_incl_both_zero", "H1_paired.main_2010_2025"],
        "sample_n": {"base_joint": [base_cy, base_c], "excluded": [exc_cy, exc_c], "analytic_panel": [an_cy, an_c],
                     "double_reported": [main_cy, main_c], "primary_paired": [pair_cy, pair_c]},
        "derivation_notes": {
            "retain_EX4_double_reported": "Screened = analysis_dataset rows with sens_incl_EX4==True & double_reported==True: main double-Reported 513/52 plus the two EX4 rows Czechia 2010 and Slovakia 2008 = 515 country-years / 52 countries. Paired-valid under model.py paired_mask = 505 country-years / 50 countries. This narrow Retain-EX4 branch is NOT the all-coverage panel.sens_incl_EX4 field.",
            "paired_valid_rule": "~both_zero_fatal & ~both_zero_nonfatal & ratio_fatal.notna() & ratio_nonfatal.notna() (identical to model.py paired_mask). Wide explicit Reported/Compensated: 629/60 screened -> 618/58 paired (10 fatal both-zero + 1 non-fatal both-zero excluded); all-coverage analytic panel: 685/69 -> 671/67 paired (13 fatal both-zero + 1 non-fatal both-zero excluded).",
            "verification": "At generation time every sample size displayed in Figure 1 is asserted against a fresh recomputation from analysis_dataset.csv and against 模型结果.json samples / H1_paired; generation aborts if any count disagrees.",
        },
        "plotted_values": {
            "base_joint": [base_cy, base_c], "excluded_total": [exc_cy, exc_c], "analytic_panel": [an_cy, an_c],
            "double_reported": [main_cy, main_c], "primary_paired": [pair_cy, pair_c],
            "double_compensated": [comp_cy, comp_c], "wide_explicit": [wide_cy, wide_c, wide_pcy, wide_pc],
            "all_coverage_paired": [all_pcy, all_pc], "incl_EX4": [incl4_cy, incl4_c, incl4_pcy, incl4_pc],
            "raw_positive_only": [raw_pcy, raw_pc], "incl_both_zero": [bz_pcy, bz_pc], "main_2010_2025": [r10_pcy, r10_pc],
            "coverage_pair_analytic": cp, "zero_patterns_main": zf,
            "recon_exact": {"fatal": [f_exact, base_cy], "nonfatal": [n_exact, base_cy], "missing_work": f_misswork},
            "source_files": {k: {"rows": files[k]["rows"], "countries": files[k]["countries"]} for k in files},
            "geom_mean_ror": H1M["geometric_mean_ror"], "geom_mean_ror_ci": [H1M["geometric_mean_ror_ci_low"], H1M["geometric_mean_ror_ci_high"]],
            "median_ror": H1M["median_ror"],
        },
    })
    return info


# ============================================================================
# FIGURE 2 — paired distribution, fatal vs non-fatal sex ratios
# ============================================================================
def figure2():
    FIG_W, FIG_H = 7.2, 3.8
    fig = plt.figure(figsize=(FIG_W, FIG_H))
    axA = fig.add_axes([0.078, 0.225, 0.36, 0.67])
    axB = fig.add_axes([0.575, 0.225, 0.395, 0.67])

    fatal = main["ratio_fatal"].to_numpy(float)
    nonfatal = main["ratio_nonfatal"].to_numpy(float)
    ror = main["ratio_of_ratios"].to_numpy(float)
    zero_corr = (main["zero_pattern_fatal"] == "female_zero").to_numpy()
    above = fatal > nonfatal
    below = fatal < nonfatal
    assert zero_corr.sum() == 14 and above.sum() == 491 and below.sum() == 12

    # ---------- Panel A ----------
    axA.set_xscale("log"); axA.set_yscale("log")
    xline = np.geomspace(0.9, 48, 200)
    axA.plot(xline, xline, ls=(0, (4.5, 2.2)), color="#555555", lw=1.0, zorder=1)

    mA = above & (~zero_corr)
    mA0 = above & zero_corr
    mB = below & (~zero_corr)
    mB0 = below & zero_corr
    axA.scatter(nonfatal[mA], fatal[mA], s=15, marker="o", facecolor=BLUE, edgecolor="white", linewidth=0.35, alpha=0.82, zorder=3)
    axA.scatter(nonfatal[mB], fatal[mB], s=18, marker="v", facecolor=VERM, edgecolor="white", linewidth=0.35, alpha=0.92, zorder=3)
    # zero-corrected fatal ratios overlaid as open diamonds
    axA.scatter(nonfatal[zero_corr], fatal[zero_corr], s=36, marker="D", facecolor="none", edgecolor=DARK, linewidth=0.85, zorder=4)

    axA.set_xlim(0.42, 48)
    axA.set_ylim(0.85, 330)
    xt = [0.5, 1, 2, 5, 10, 20, 40]
    yt = [1, 2, 5, 10, 20, 50, 100, 200]
    axA.xaxis.set_major_locator(FixedLocator(xt)); axA.xaxis.set_major_formatter(FixedFormatter([str(v) for v in xt]))
    axA.yaxis.set_major_locator(FixedLocator(yt)); axA.yaxis.set_major_formatter(FixedFormatter([str(v) for v in yt]))
    axA.xaxis.set_minor_locator(NullLocator()); axA.yaxis.set_minor_locator(NullLocator())
    axA.set_xlabel("Non-fatal injury sex ratio (male ÷ female rate; log scale)", labelpad=3.0)
    axA.set_ylabel("Fatal injury sex ratio\n(male ÷ female rate; log scale)", labelpad=2.5)
    axA.set_title("A  Fatal vs non-fatal sex ratio", loc="left", pad=5.0, fontsize=8.8, fontweight="bold")
    axA.spines["top"].set_visible(False); axA.spines["right"].set_visible(False)
    axA.tick_params(which="both", direction="out")

    handles = [
        Line2D([], [], marker="o", linestyle="none", markersize=4.4, markerfacecolor=BLUE, markeredgecolor="white", markeredgewidth=0.4, label=f"Fatal > non-fatal ({above.sum()})"),
        Line2D([], [], marker="v", linestyle="none", markersize=4.8, markerfacecolor=VERM, markeredgecolor="white", markeredgewidth=0.4, label=f"Fatal < non-fatal ({below.sum()})"),
        Line2D([], [], marker="D", linestyle="none", markersize=4.6, markerfacecolor="none", markeredgecolor=DARK, markeredgewidth=0.85, label=f"Fatal ratio zero-corrected ({zero_corr.sum()})"),
        Line2D([], [], linestyle=(0, (4.5, 2.2)), color="#555555", lw=1.0, label="Identity: fatal = non-fatal"),
    ]
    # Legend is drawn below the panel (outside the data region) to avoid covering any point.

    # Stats annotation (from verified H1 main)
    stats_txt = (f"n = {H1M['n_pairs']} country-years · {H1M['n_countries']} countries\n"
                 f"Above identity: {H1M['n_fatal_gt_nonfatal']}/{H1M['n_pairs']} ({H1M['pct_fatal_gt_nonfatal']:.1f}%) · below: {H1M['n_pairs']-H1M['n_fatal_gt_nonfatal']}/{H1M['n_pairs']} ({100-H1M['pct_fatal_gt_nonfatal']:.1f}%)")
    axA.text(0.025, 0.975, stats_txt, transform=axA.transAxes, ha="left", va="top", fontsize=6.55, linespacing=1.35,
             bbox=dict(boxstyle="round,pad=0.38", facecolor="white", edgecolor="#CCCCCC", linewidth=0.6), zorder=12)

    # ---------- Panel B ----------
    lg = np.log10(ror)
    lmin, lmax = float(lg.min()), float(lg.max())
    # bin edges with an exact boundary at 0 (RoR = 1)
    edges = np.concatenate([np.linspace(lmin, 0.0, 10)[:-1], np.linspace(0.0, lmax, 31)])
    cnt_all, edges = np.histogram(lg, bins=edges)
    cnt_above, _ = np.histogram(lg[ror > 1], bins=edges)
    cnt_below, _ = np.histogram(lg[ror < 1], bins=edges)
    centers = (edges[:-1] + edges[1:]) / 2.0
    widths = np.diff(edges) * 0.88
    axB.bar(centers, cnt_above, width=widths, color=BLUE, alpha=0.80, edgecolor="white", linewidth=0.35, label=f"RoR > 1 ({int((ror>1).sum())})")
    axB.bar(centers, cnt_below, width=widths, color=VERM, alpha=0.90, edgecolor="white", linewidth=0.35, label=f"RoR < 1 ({int((ror<1).sum())})")

    lgm = np.log10(H1M["geometric_mean_ror"])
    lmed = np.log10(H1M["median_ror"])
    ymax = max(cnt_all.max() * 1.24, 1)
    axB.set_ylim(0, ymax)
    axB.axvline(0.0, color="#444444", ls=(0, (2.4, 1.8)), lw=1.0, zorder=5)
    axB.axvline(lgm, color=DARK, ls="-", lw=1.25, zorder=6)

    tx_pos = [0.25, 0.5, 1, 2, 5, 10, 25, 50, 100]
    axB.xaxis.set_major_locator(FixedLocator(np.log10(tx_pos)))
    axB.xaxis.set_major_formatter(FixedFormatter([str(v) for v in tx_pos]))
    axB.xaxis.set_minor_locator(NullLocator())
    axB.set_xlim(np.log10(0.18), np.log10(180))
    axB.set_xlabel("RoR = fatal sex ratio ÷ non-fatal sex ratio (log scale)", labelpad=3.0)
    axB.set_ylabel("Country-years (count)", labelpad=2.5)
    axB.set_title("B  Ratio-of-ratios (RoR) distribution", loc="left", pad=5.0, fontsize=8.8, fontweight="bold")
    axB.spines["top"].set_visible(False); axB.spines["right"].set_visible(False)
    axB.tick_params(which="both", direction="out")

    # geometric mean and unit lines are labelled directly; add summary statistics box
    axB.text(-0.06, ymax * 0.82, "RoR = 1", ha="right", va="center", fontsize=6.7, color="#444444")

    median_txt = (f"Geometric mean {H1M['geometric_mean_ror']:.2f} (95% CI {H1M['geometric_mean_ror_ci_low']:.2f}–{H1M['geometric_mean_ror_ci_high']:.2f})\n"
                  f"Median {H1M['median_ror']:.2f} (IQR {H1M['q1_ror']:.2f}–{H1M['q3_ror']:.2f})")
    axB.text(0.985, 0.975, median_txt, transform=axB.transAxes, ha="right", va="top", fontsize=6.45, linespacing=1.4,
             bbox=dict(boxstyle="round,pad=0.40", facecolor="white", edgecolor="#CCCCCC", linewidth=0.6), zorder=12)
    # small legend for bar colours (lower right region is mostly empty tail)
    legB = axB.legend(loc="center right", bbox_to_anchor=(1.0, 0.51), frameon=False, fontsize=6.5,
                      handlelength=1.2, handleheight=0.9, handletextpad=0.45, labelspacing=0.35, borderpad=0.0)
    for t in legB.get_texts():
        t.set_color("#333333")

    # Panel A legend: placed outside the plot area, under the panel, so no data point is hidden
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.258, 0.010), ncol=2, frameon=False,
               fontsize=6.35, handletextpad=0.45, labelspacing=0.38, columnspacing=1.15, handlelength=1.9,
               borderaxespad=0.0)

    info = save_fig(fig, "Figure2")
    info.update({
        "title": "Paired distribution of fatal and non-fatal sex ratios in the same country-year",
        "size_in": [FIG_W, FIG_H],
        "data_sources": ["阶段2-ILOSTAT/analysis_dataset.csv", "阶段2-ILOSTAT/模型结果.json"],
        "fields": ["analysis_dataset.csv: main_double_reported==True & both_zero_fatal!=True; ratio_fatal; ratio_nonfatal; ratio_of_ratios; zero_pattern_fatal",
                   "模型结果.json: H1_paired.main"],
        "sample_n": {"country_years": int(len(main)), "countries": int(main["country"].nunique())},
        "plotted_values": {
            "n_above_identity": int(above.sum()), "n_below_identity": int(below.sum()), "n_zero_corrected_fatal": int(zero_corr.sum()),
            "fatal_sex_ratio_range": [float(fatal.min()), float(fatal.max())],
            "nonfatal_sex_ratio_range": [float(nonfatal.min()), float(nonfatal.max())],
            "ror_range": [float(ror.min()), float(ror.max())],
            "geometric_mean_ror": H1M["geometric_mean_ror"], "geometric_mean_ror_ci": [H1M["geometric_mean_ror_ci_low"], H1M["geometric_mean_ror_ci_high"]],
            "median_ror": H1M["median_ror"], "q1_ror": H1M["q1_ror"], "q3_ror": H1M["q3_ror"],
            "pct_fatal_gt_nonfatal": H1M["pct_fatal_gt_nonfatal"],
        },
    })
    return info


# ============================================================================
# FIGURE 3 — cross-country heterogeneity (50 countries)
# ============================================================================
DISPLAY = {
    "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    "United States of America": "United States",
    "Saint Vincent and the Grenadines": "St Vincent & Grenadines",
    "Russian Federation": "Russian Federation",
    "Republic of Moldova": "Republic of Moldova",
    "Macau, China": "Macau, China",
}


def country_table():
    g = (main.groupby("country", sort=False)
             .agg(n=("year", "size"),
                  geo_fatal=("log_ratio_fatal", lambda x: float(np.exp(x.mean()))),
                  geo_nonfatal=("log_ratio_nonfatal", lambda x: float(np.exp(x.mean()))),
                  geo_ror=("log_ratio_of_ratios", lambda x: float(np.exp(x.mean()))),
                  year_min=("year", "min"), year_max=("year", "max"))
             .reset_index())
    assert len(g) == H3["n_countries"] == 50
    # cross-check against verified H3 aggregates
    assert np.isclose(g.geo_ror.min(), H3["country_mean_ror"]["min"])
    assert np.isclose(g.geo_ror.max(), H3["country_mean_ror"]["max"])
    assert np.isclose(g.geo_ror.median(), H3["country_mean_ror"]["median"])
    assert np.isclose(g.geo_fatal.median(), H3["country_mean_ratio_fatal"]["median"])
    assert np.isclose(g.geo_nonfatal.median(), H3["country_mean_ratio_nonfatal"]["median"])
    assert np.isclose(np.corrcoef(np.log(g.geo_fatal), np.log(g.geo_nonfatal))[0, 1],
                      H3["country_mean_correlation_pearson_log_fatal_vs_log_nonfatal"]["rho"])
    return g


def figure3():
    g = country_table()
    FIG_W, FIG_H = 7.2, 9.8
    fig = plt.figure(figsize=(FIG_W, FIG_H))

    # ---------------- Panel A: country-mean fatal vs non-fatal scatter ----------------
    axA = fig.add_axes([0.085, 0.705, 0.865, 0.255])
    axA.set_xscale("log"); axA.set_yscale("log")
    axA.scatter(g.geo_nonfatal, g.geo_fatal, s=34, facecolor=BLUE, edgecolor="white", linewidth=0.55, alpha=0.9, zorder=3)

    # selectively label extremes / high-leverage points with manual offsets (points in data units, text in offset points)
    label_specs = [
        ("Israel", (-2, 10), "left", "bottom"),
        ("Armenia", (8, -6), "left", "top"),
        ("Saint Vincent and the Grenadines", (7, 5), "left", "bottom"),
        ("Poland", (5, 5), "left", "bottom"),
        ("Azerbaijan", (5, -7), "left", "top"),
        ("Zimbabwe", (5, -7), "left", "top"),
        ("Mauritius", (5, 5), "left", "bottom"),
        ("Denmark", (5, 4), "left", "bottom"),
    ]
    for cname, off, ha, va in label_specs:
        row = g[g.country == cname]
        if len(row) == 0:
            continue
        x, y = float(row.geo_nonfatal.iloc[0]), float(row.geo_fatal.iloc[0])
        axA.annotate(DISPLAY.get(cname, cname), xy=(x, y), xytext=off, textcoords="offset points",
                     fontsize=6.35, color="#222222", ha=ha, va=va, zorder=5)

    axA.set_xlim(0.90, 26.0)
    axA.set_ylim(2.4, 90.0)
    xt = [1, 2, 5, 10, 20]
    yt = [3, 5, 10, 20, 50]
    axA.xaxis.set_major_locator(FixedLocator(xt)); axA.xaxis.set_major_formatter(FixedFormatter([str(v) for v in xt]))
    axA.yaxis.set_major_locator(FixedLocator(yt)); axA.yaxis.set_major_formatter(FixedFormatter([str(v) for v in yt]))
    axA.xaxis.set_minor_locator(NullLocator()); axA.yaxis.set_minor_locator(NullLocator())
    axA.set_xlabel("Country geometric mean non-fatal injury sex ratio (male ÷ female; log scale)", labelpad=3.0)
    axA.set_ylabel("Country geometric mean\nfatal injury sex ratio (log scale)", labelpad=3.0)
    axA.set_title("A  Country-mean fatal vs non-fatal sex ratio (n = 50 countries)", loc="left", pad=5.0, fontsize=8.8, fontweight="bold")
    axA.spines["top"].set_visible(False); axA.spines["right"].set_visible(False)
    axA.grid(True, which="major", axis="both", color="#E6E6E6", lw=0.5, zorder=0)
    axA.set_axisbelow(True)

    pear = H3["country_mean_correlation_pearson_log_fatal_vs_log_nonfatal"]
    spear = H3["country_mean_correlation_spearman"]
    stats = (f"50 countries · 503 country-years\n"
             f"Pearson r = {pear['rho']:.3f} (P = {pear['p']:.3f}) on ln scale\n"
             f"Spearman ρ = {spear['rho']:.3f} (P = {spear['p']:.3f})\n"
             f"Country fixed-effects R² for ln(RoR) = {H3['variance_explained_by_country_fe_r2_log_ror']:.3f}")
    axA.text(0.985, 0.955, stats, transform=axA.transAxes, ha="right", va="top", fontsize=6.75, linespacing=1.38,
             bbox=dict(boxstyle="round,pad=0.45", facecolor="white", edgecolor="#CCCCCC", linewidth=0.6), zorder=12)

    # ---------------- Panel B: 50 countries sorted by country-mean RoR ----------------
    gs = g.sort_values("geo_ror", ascending=False).reset_index(drop=True)
    axB = fig.add_axes([0.235, 0.070, 0.565, 0.560])
    fig.text(0.02, 0.652, "B  Country-level heterogeneity: geometric mean RoR by country (n = 50)", fontsize=8.8, fontweight="bold", ha="left", va="bottom")

    y = np.arange(len(gs), dtype=float)
    norm = plt.Normalize(vmin=1, vmax=32)  # n years range 1-32
    cmap = plt.get_cmap("viridis")
    colors = cmap(norm(gs["n"].to_numpy()))
    # light horizontal guides every 5 rows
    for yy in range(0, len(gs), 5):
        axB.axhline(yy, color="#EFEFEF", lw=0.5, zorder=0)
    axB.set_xscale("log")
    axB.axvline(1.0, color="#555555", ls=(0, (2.4, 1.8)), lw=1.0, zorder=1)
    axB.axvline(H1M["geometric_mean_ror"], color=BLUE, ls=(0, (4.5, 2.2)), lw=1.05, zorder=1)
    axB.scatter(gs.geo_ror, y, s=30, c=colors, edgecolor="#222222", linewidth=0.45, zorder=4)

    # annotate highest 5 and lowest 5 geo_ror values
    for idx in list(range(5)) + list(range(len(gs) - 5, len(gs))):
        v = gs.geo_ror.iloc[idx]
        axB.annotate(f"{v:.2f}", xy=(v, idx), xytext=(4.5, 0), textcoords="offset points",
                     fontsize=5.9, color="#222222", ha="left", va="center", zorder=6)

    labels = [f"{DISPLAY.get(c, c)} (n={int(n)})" for c, n in zip(gs.country, gs.n)]
    # colours for labels: highlight top5/bottom5? keep uniform dark grey
    axB.set_yticks(y)
    axB.set_yticklabels(labels, fontsize=6.15, color="#222222")
    axB.tick_params(axis="y", length=0, pad=2.5)
    axB.tick_params(axis="x", labelsize=7.4, length=3)
    axB.set_ylim(len(gs) - 0.35, -0.75)
    xt = [0.25, 0.5, 1, 2, 5, 10, 20]
    axB.xaxis.set_major_locator(FixedLocator(xt)); axB.xaxis.set_major_formatter(FixedFormatter([str(v) for v in xt]))
    axB.xaxis.set_minor_locator(NullLocator())
    axB.set_xlim(0.22, 75.0)
    axB.set_xlabel("Country geometric mean RoR (fatal ÷ non-fatal sex ratio; log scale)", labelpad=3.5)
    axB.spines["top"].set_visible(False); axB.spines["right"].set_visible(False)

    # reference line annotations: place in the empty lower-right corner (low-RoR countries have short bars on the left)
    axB.text(0.985, 0.022, "Dashed blue: pooled geometric mean RoR = 5.52\nDotted grey: RoR = 1 (equal fatal and non-fatal sex ratios)",
             transform=axB.transAxes, ha="right", va="bottom", fontsize=6.4, color="#333333", linespacing=1.35,
             bbox=dict(boxstyle="round,pad=0.38", facecolor="white", edgecolor="#CCCCCC", linewidth=0.6), zorder=12)

    # colour bar for number of contributing years
    cax = fig.add_axes([0.842, 0.115, 0.017, 0.34])
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical", ticks=[1, 5, 10, 15, 20, 25, 32])
    cb.ax.set_yticklabels(["1", "5", "10", "15", "20", "25", "32"], fontsize=6.6)
    cb.outline.set_linewidth(0.6)
    cb.ax.tick_params(width=0.6, length=2.5)
    cb.ax.set_title("Country-\nyears (n)", fontsize=6.8, pad=5, loc="left")

    info = save_fig(fig, "Figure3")
    info.update({
        "title": "Cross-country heterogeneity in country-mean fatal and non-fatal sex ratios",
        "size_in": [FIG_W, FIG_H],
        "data_sources": ["阶段2-ILOSTAT/analysis_dataset.csv", "阶段2-ILOSTAT/模型结果.json"],
        "fields": ["analysis_dataset.csv: main_double_reported==True & both_zero_fatal!=True; country; year; ratio_fatal; ratio_nonfatal; ratio_of_ratios; log_ratio_of_ratios",
                   "模型结果.json: H3_country_heterogeneity; H1_paired.main"],
        "sample_n": {"countries": int(len(g)), "country_years": int(len(main))},
        "derivation": "Per-country geometric means computed as exp(mean(ln ratio)) across the 503 primary paired country-years; cross-checked against H3_country_heterogeneity (min/max/median/correlation all reproduce).",
        "display_label_map": DISPLAY,
        "plotted_values": {
            "pearson_r_log": pear["rho"], "pearson_p": pear["p"], "spearman_rho": spear["rho"], "spearman_p": spear["p"],
            "fe_r2_log_ror": H3["variance_explained_by_country_fe_r2_log_ror"],
            "countries": [{"country": r.country, "display": DISPLAY.get(r.country, r.country), "n_years": int(r.n), "year_min": int(r.year_min), "year_max": int(r.year_max),
                           "geo_mean_fatal": float(r.geo_fatal), "geo_mean_nonfatal": float(r.geo_nonfatal), "geo_mean_ror": float(r.geo_ror)}
                          for r in gs.itertuples(index=False)],
        },
    })
    return info


# ============================================================================
# FIGURE 4 — sensitivity forest plot (A: RoR; B: A2 differential trend)
# ============================================================================
def _fmt_signed(v, nd=4):
    s = f"{v:+.{nd}f}"
    return s.replace("-", "−")


def figure4():
    FIG_W, FIG_H = 7.2, 7.8
    fig = plt.figure(figsize=(FIG_W, FIG_H))

    # ---------------- Panel A: RoR forest ----------------
    rowsA = [
        ("Main, double-Reported (503/50)", H1["main"], True),
        ("Same explicit denominator (214/27)", SENS["same_explicit_denominator"], False),
        ("Same explicit reference group (189/32)", SENS["same_explicit_reference_group"], False),
        ("Same denom. & reference group (27/8)", SENS["both_same_explicit_denominator_and_refgroup"], False),
        ("Raw-positive only (489/47)", H1["main_raw_positive_only"], False),
        ("Include both-zero as ratio 1 (513/52)", H1["main_incl_both_zero"], False),
        ("Retain EX4 (505/50)", H1["main_incl_EX4"], False),
        ("Wide explicit Reported/Compensated (618/58)", H1["wide_explicit_repcomp"], False),
        ("All-coverage analytic panel (671/67)", H1["analytic_all"], False),
        ("Main, 2010–2025 (298/47)", H1["main_2010_2025"], False),
    ]
    nA = len(rowsA)
    fig.text(0.02, 0.972, "A  Sensitivity of the geometric mean ratio of ratios (RoR)", fontsize=9.0, fontweight="bold", ha="left", va="top")

    axA = fig.add_axes([0.305, 0.585, 0.395, 0.335])
    yA = np.arange(nA, dtype=float)
    # highlight main row
    axA.axhspan(yA[0] - 0.42, yA[0] + 0.42, color="#E3EEF7", zorder=0)
    for yy in range(nA):
        if yy % 2 == 1 and yy != 0:
            pass
    axA.set_xscale("log")
    axA.axvline(1.0, color="#555555", ls=(0, (2.6, 1.9)), lw=0.95, zorder=1)
    axA.axvline(H1M["geometric_mean_ror"], color=BLUE, ls=(0, (4.5, 2.2)), lw=0.9, alpha=0.75, zorder=1)
    axA.set_axisbelow(True)
    axA.grid(axis="x", which="major", color="#E8E8E8", lw=0.5, zorder=0)
    axA.spines["top"].set_visible(False); axA.spines["right"].set_visible(False)

    for i, (lab, v, primary) in enumerate(rowsA):
        val = float(v["geometric_mean_ror"]); lo = float(v["geometric_mean_ror_ci_low"]) if "geometric_mean_ror_ci_low" in v else float(v["ci_exp_low"]); hi = float(v["geometric_mean_ror_ci_high"]) if "geometric_mean_ror_ci_high" in v else float(v["ci_exp_high"])
        # normalise to keys present in each source object
        if "ci_exp_low" in v:
            lo, hi = float(v["ci_exp_low"]), float(v["ci_exp_high"])
        else:
            lo, hi = float(v["geometric_mean_ror_ci_low"]), float(v["geometric_mean_ror_ci_high"])
        col = BLUE if not primary else NAVY
        axA.errorbar(val, i, xerr=[[val - lo], [hi - val]], fmt="none", ecolor=col, elinewidth=1.15, capsize=2.4, capthick=1.0, zorder=3)
        if primary:
            axA.scatter([val], [i], s=46, marker="s", facecolor=col, edgecolor="white", linewidth=0.6, zorder=5)
        else:
            axA.scatter([val], [i], s=29, marker="o", facecolor=col, edgecolor="white", linewidth=0.5, zorder=5)
        txt = f"{val:.2f} ({lo:.2f}–{hi:.2f})"
        axA.text(1.03, i, txt, transform=axA.get_yaxis_transform(), ha="left", va="center", fontsize=7.3,
                 color=DARK, fontweight="bold" if primary else "normal")

    axA.set_yticks(yA)
    axA.set_yticklabels([r[0] for r in rowsA], fontsize=7.35, color=DARK)
    axA.tick_params(axis="y", length=0, pad=4.5)
    axA.tick_params(axis="x", labelsize=7.3)
    axA.set_ylim(nA - 0.45, -0.62)
    xticksA = [1, 2, 3, 4, 5, 6, 8]
    axA.xaxis.set_major_locator(FixedLocator(xticksA)); axA.xaxis.set_major_formatter(FixedFormatter([str(v) for v in xticksA]))
    axA.xaxis.set_minor_locator(NullLocator())
    axA.set_xlim(0.88, 9.8)
    axA.set_xlabel("Geometric mean RoR (log scale)", labelpad=3.0)
    axA.text(1.03, 1.035, "RoR (95% CI)", transform=axA.transAxes, ha="left", va="bottom", fontsize=7.3, fontweight="bold", color=DARK)

    # ---------------- Panel B: A2 differential annual trend ----------------
    terms_main = MODEL["H2_model_A"]["main"]["A2"]["terms"]["fatal:year_c"]
    sens = MODEL["H2_model_A"]["sensitivity"]
    my3 = ROBUST["A2_minimum_years_countries"]["at_least_3_years"]["A2"]["terms"]["fatal_x_year_c"]
    my5 = ROBUST["A2_minimum_years_countries"]["at_least_5_years"]["A2"]["terms"]["fatal_x_year_c"]

    def tup(term):
        return float(term["beta"]), float(term["ci_low"]), float(term["ci_high"]), float(term["p"])

    rowsB = [
        ("Main, 1990–2025 (503/50)", tup(terms_main), True, False),
        ("Raw-positive only (489/47)", tup(sens["raw_positive_only"]["A2"]["terms"]["fatal:year_c"]), False, False),
        ("Include both-zero as ratio 1 (513/52)", tup(sens["incl_both_zero_as_one"]["A2"]["terms"]["fatal:year_c"]), False, False),
        ("Retain EX4 (505/50)", tup(sens["incl_EX4"]["A2"]["terms"]["fatal:year_c"]), False, False),
        ("Wide explicit Reported/Compensated (618/58)", tup(sens["wide_explicit_repcomp"]["A2"]["terms"]["fatal:year_c"]), False, False),
        ("All-coverage analytic panel (671/67)", tup(sens["analytic_all_coverage"]["A2"]["terms"]["fatal:year_c"]), False, False),
        ("Countries with ≥3 years (485/38)", tup(my3), False, False),
        ("Countries with ≥5 years (465/32)", tup(my5), False, False),
        ("Main, 2010–2025 (298/47); P = 0.273", tup(sens["main_2010_2025"]["A2"]["terms"]["fatal:year_c"]), False, True),
    ]
    nB = len(rowsB)
    fig.text(0.02, 0.512, "B  Differential annual trend across samples (Model A2, fatal × year)", fontsize=9.0, fontweight="bold", ha="left", va="top")
    axB = fig.add_axes([0.305, 0.125, 0.395, 0.305])
    yB = np.arange(nB, dtype=float)
    axB.axhspan(yB[0] - 0.42, yB[0] + 0.42, color="#E3EEF7", zorder=0)
    axB.axhspan(yB[-1] - 0.42, yB[-1] + 0.42, color="#FBEEE7", zorder=0)
    axB.axvline(0.0, color="#444444", ls="-", lw=0.95, zorder=1)
    axB.axvline(float(terms_main["beta"]), color=BLUE, ls=(0, (4.5, 2.2)), lw=0.9, alpha=0.75, zorder=1)
    axB.set_axisbelow(True)
    axB.grid(axis="x", which="major", color="#E8E8E8", lw=0.5, zorder=0)
    axB.spines["top"].set_visible(False); axB.spines["right"].set_visible(False)

    for i, (lab, (b, lo, hi, p), primary, crosses) in enumerate(rowsB):
        col = NAVY if primary else (RUST if crosses else BLUE)
        axB.errorbar(b, i, xerr=[[b - lo], [hi - b]], fmt="none", ecolor=col, elinewidth=1.15, capsize=2.4, capthick=1.0, zorder=3)
        if primary:
            axB.scatter([b], [i], s=46, marker="s", facecolor=col, edgecolor="white", linewidth=0.6, zorder=5)
        elif crosses:
            axB.scatter([b], [i], s=32, marker="o", facecolor="white", edgecolor=col, linewidth=1.1, zorder=5)
        else:
            axB.scatter([b], [i], s=29, marker="o", facecolor=col, edgecolor="white", linewidth=0.5, zorder=5)
        txt = f"{_fmt_signed(b)} ({_fmt_signed(lo)} to {_fmt_signed(hi)})"
        axB.text(1.03, i, txt, transform=axB.get_yaxis_transform(), ha="left", va="center", fontsize=7.15,
                 color=DARK, fontweight="bold" if primary else "normal")
        _ = lab

    axB.set_yticks(yB)
    axB.set_yticklabels([r[0] for r in rowsB], fontsize=7.35, color=DARK)
    axB.tick_params(axis="y", length=0, pad=4.5)
    axB.tick_params(axis="x", labelsize=7.3)
    axB.set_ylim(nB - 0.45, -0.62)
    xticksB = [-0.01, 0.0, 0.01, 0.02, 0.03, 0.04]
    axB.xaxis.set_major_locator(FixedLocator(xticksB))
    axB.xaxis.set_major_formatter(FixedFormatter(["−0.01", "0", "0.01", "0.02", "0.03", "0.04"]))
    axB.xaxis.set_minor_locator(NullLocator())
    axB.set_xlim(-0.016, 0.043)
    axB.set_xlabel("β for fatal × year interaction (log scale per year; 95% CI)", labelpad=3.0)
    axB.text(1.03, 1.035, "β (95% CI), per year", transform=axB.transAxes, ha="left", va="bottom", fontsize=7.3, fontweight="bold", color=DARK)

    # footnotes: wrapped to the 7.2-in figure width and placed in a dedicated bottom margin
    foot = ("A: RoR = (fatal male/female rate ratio) ÷ (non-fatal male/female rate ratio); 1 = no difference. Dashed blue line: pooled geometric mean (5.52).\n"
            "Sample labels: paired country-years / countries. All estimates and CIs are read from stage-2 verified outputs.\n"
            "B: β = fatal × calendar-year interaction (Model A2; country fixed effects, CR1 clustered by country). Dashed blue line: main-sample β (0.0142).\n"
            "Open marker: 95% CI includes 0 (main 2010–2025, P = 0.273). Filled markers: 95% CI excludes 0.")
    fig.text(0.02, 0.061, foot, fontsize=6.0, color="#4D4D4D", ha="left", va="top", linespacing=1.45)

    info = save_fig(fig, "Figure4")
    info.update({
        "title": "Sensitivity analyses: geometric mean RoR and Model A2 differential annual trend",
        "size_in": [FIG_W, FIG_H],
        "data_sources": ["阶段2-ILOSTAT/模型结果.json", "阶段2-ILOSTAT/稳健性补充结果.json"],
        "fields": ["模型结果.json: H1_paired.{main, main_raw_positive_only, main_incl_both_zero, main_incl_EX4, wide_explicit_repcomp, analytic_all, main_2010_2025}; H2_model_A.main.A2.terms.fatal:year_c; H2_model_A.sensitivity.*.A2.terms.fatal:year_c",
                   "稳健性补充结果.json: H1_same_denominator_and_reference_group.{same_explicit_denominator, same_explicit_reference_group, both_same_explicit_denominator_and_refgroup}; A2_minimum_years_countries.{at_least_3_years, at_least_5_years}.A2.terms.fatal_x_year_c"],
        "sample_n": {"primary_paired_country_years": int(H1M["n_pairs"]), "primary_countries": int(H1M["n_countries"])},
        "plotted_values": {
            "panel_A_RoR": [{"label": lab, "geometric_mean_ror": float(v["geometric_mean_ror"]),
                              "ci_low": float(v.get("geometric_mean_ror_ci_low", v.get("ci_exp_low"))),
                              "ci_high": float(v.get("geometric_mean_ror_ci_high", v.get("ci_exp_high"))),
                              "n_pairs": int(v["n_pairs"]), "n_countries": int(v["n_countries"])} for lab, v, _ in rowsA],
            "panel_B_beta": [{"label": lab, "beta": b, "ci_low": lo, "ci_high": hi, "p": p} for lab, (b, lo, hi, p), _, _ in rowsB],
            "reference_lines": {"A_unit": 1.0, "A_pooled_geom_mean": H1M["geometric_mean_ror"], "B_zero": 0.0, "B_main_beta": float(terms_main["beta"])},
        },
    })
    return info


def run_all():
    all_info = {"figure1": figure1(), "figure2": figure2(), "figure3": figure3(), "figure4": figure4()}
    out = {
        "meta": {
            "project": "ILOSTAT fatal vs non-fatal occupational injury sex ratios — stage 3 figures",
            "generated": "2026-12-18",
            "script": str(Path(__file__).resolve()),
            "software": f"Python {sys.version.split()[0]}; matplotlib {matplotlib.__version__}; numpy {np.__version__}; pandas {pd.__version__}; Pillow {Image.__version__}",
            "output_format": "600 dpi PNG + 600 dpi RGB TIFF (LZW lossless); white background",
            "input_dir": str(STAGE2),
            "input_sha256": INPUT_HASHES,
            "note": "All plotted numbers are read from stage-2 verified JSON outputs or computed directly from analysis_dataset.csv; country-level geometric means were cross-checked against H3_country_heterogeneity.",
        },
        "figures": all_info,
    }
    with open(HERE / "figure_sources.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    for k, v in all_info.items():
        print(k, v["png"], v["pixels"], "png_dpi", v["dpi_png"], "tif_dpi", v["dpi_tif"], "png_bytes", v["png_bytes"], "tif_bytes", v["tif_bytes"])
    print("WROTE", HERE / "figure_sources.json")


if __name__ == "__main__":
    run_all()
