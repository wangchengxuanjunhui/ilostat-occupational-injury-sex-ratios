# -*- coding: utf-8 -*-
"""Read-only verification of the ILOSTAT reproducibility package (task-36).

Checks, without writing any file:
  1. Every listed file exists and matches bytes + SHA-256 in Data_and_code_manifest.json.
  2. Hashes recorded elsewhere (download_log.json, counts_stage2.json, figure_sources.json) match actual files.
  3. Raw indicator files: rows / countries / key uniqueness / TOC metadata match recorded values.
  4. analysis_dataset.csv: shape, duplicate key, sample counts, flags, coding crosswalks, reconciliation, zero patterns.
  5. model / robustness JSON: key sample counts and headline numbers consistent with the dataset and counts_stage2.json.
  6. Figures: pixel sizes and byte sizes match figure_sources.json.
Exit code 0 iff all checks pass.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
S2 = ROOT / "论文流水线" / "阶段2-ILOSTAT"
S3 = ROOT / "论文流水线" / "阶段3-ILOSTAT"
CACHE = ROOT / "_src" / "cluster" / "paper-radar" / "_cache"

results: list[tuple[bool, str, str]] = []


def check(ok: bool, label: str, detail: str = "") -> bool:
    results.append((bool(ok), label, detail))
    print(("PASS  " if ok else "FAIL  ") + label + ((" :: " + detail) if detail else ""))
    return bool(ok)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    print("verify_reproducibility.py | Python", sys.version.split()[0], "| pandas", pd.__version__, "| numpy", np.__version__)

    # ---------- 1. manifest hash/bytes ----------
    manifest_path = HERE / "Data_and_code_manifest.json"
    if not manifest_path.is_file():
        print("FAIL  manifest missing:", manifest_path)
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    print("manifest SHA-256:", sha256(manifest_path))
    files = manifest["files"]
    by_id = {f["id"]: f for f in files}
    bad = []
    for f in files:
        p = ROOT / f["path"]
        if not p.is_file():
            bad.append((f["id"], "missing"))
            continue
        b = p.stat().st_size
        if b != f["bytes"]:
            bad.append((f["id"], f"bytes {b} != {f['bytes']}"))
            continue
        s = sha256(p)
        if s != f["sha256"]:
            bad.append((f["id"], "sha256 mismatch"))
    check(len(bad) == 0, "manifest files: existence + bytes + SHA-256", f"{len(files) - len(bad)}/{len(files)} match" + ("" if not bad else f"; problems={bad[:8]}"))
    check(len(files) == manifest["meta"]["n_files"] and sum(f["bytes"] for f in files) == manifest["meta"]["total_bytes_listed"],
          "manifest summary counts/bytes self-consistent", f"n_files={len(files)}, total_bytes={sum(f['bytes'] for f in files)}")

    # ---------- 2. hashes recorded elsewhere ----------
    dl = json.loads((S2 / "download_log.json").read_text(encoding="utf-8"))
    okdl = 0
    for rec in dl:
        p = S2 / "raw" / (rec["id"] + ".csv")
        if p.is_file() and p.stat().st_size == rec["bytes"] and sha256(p) == rec["sha256"]:
            okdl += 1
    check(okdl == len(dl) == 3, "download_log.json bytes/SHA-256 vs raw files", f"{okdl}/{len(dl)}")

    cnt = json.loads((S2 / "counts_stage2.json").read_text(encoding="utf-8"))
    idmap = {
        "INJ_FATL_SEX_MIG_NB_A": ("raw_nb_fatal", S2 / "raw" / "INJ_FATL_SEX_MIG_NB_A.csv"),
        "INJ_NFTL_SEX_MIG_NB_A": ("raw_nb_nonfatal", S2 / "raw" / "INJ_NFTL_SEX_MIG_NB_A.csv"),
        "INJ_WORK_SEX_MIG_NB_A": ("raw_work", S2 / "raw" / "INJ_WORK_SEX_MIG_NB_A.csv"),
        "INJ_FATL_SEX_MIG_RT_A": ("cache_rt_fatal", CACHE / "INJ_FATL_SEX_MIG_RT_A.csv"),
        "INJ_NFTL_SEX_MIG_RT_A": ("cache_rt_nonfatal", CACHE / "INJ_NFTL_SEX_MIG_RT_A.csv"),
    }
    okc = 0
    for iid, (mid, p) in idmap.items():
        rec = cnt["sources"]["files"][iid]
        if p.is_file() and p.stat().st_size == rec["bytes"] and sha256(p) == rec["sha256"] and rec["sha256"] == by_id[mid]["sha256"]:
            okc += 1
    check(okc == 5, "counts_stage2.json sources.files bytes/SHA-256 vs actual files", f"{okc}/5")

    fs = json.loads((S3 / "figures" / "figure_sources.json").read_text(encoding="utf-8"))
    fmap = {"模型结果.json": "model_json", "稳健性补充结果.json": "robustness_json", "counts_stage2.json": "counts_json", "analysis_dataset.csv": "analysis_dataset"}
    okf = 0
    for fn, mid in fmap.items():
        if fs["meta"]["input_sha256"][fn] == by_id[mid]["sha256"] == sha256(ROOT / by_id[mid]["path"]):
            okf += 1
    check(okf == 4, "figure_sources.json meta.input_sha256 vs actual stage-2 inputs", f"{okf}/4")

    # ---------- 3. raw files: rows, countries, keys, TOC ----------
    toc = pd.read_csv(CACHE / "ilostat_toc.csv", low_memory=False)
    toc_ids = set(toc["id"].astype(str)) if "id" in toc.columns else set()
    exp_rows = {"INJ_FATL_SEX_MIG_NB_A": (9176, 153, 1970, 2025), "INJ_NFTL_SEX_MIG_NB_A": (10095, 152, 1970, 2025),
                "INJ_WORK_SEX_MIG_NB_A": (4867, 121, 1970, 2025), "INJ_FATL_SEX_MIG_RT_A": (5033, 131, 1969, 2025),
                "INJ_NFTL_SEX_MIG_RT_A": (4932, 126, 1970, 2025)}
    for iid, (mid, p) in idmap.items():
        df = pd.read_csv(p, low_memory=False)
        keys = ["ref_area.label", "time", "sex.label", "classif1.label"]
        exp = exp_rows[iid]
        obs = (len(df), df["ref_area.label"].nunique(), int(df["time"].min()), int(df["time"].max()))
        dup = int(df.duplicated(keys).sum())
        ok = obs == exp and dup == 0
        toc_ok = None
        if iid in toc_ids:
            r = toc.loc[toc["id"].astype(str) == iid].iloc[0]
            toc_ok = (int(r["n.records"]) == len(df) and int(r["n.ref_area"]) == df["ref_area.label"].nunique())
            ok = ok and toc_ok
        check(ok, f"raw {iid}", f"rows={obs[0]}, countries={obs[1]}, years={obs[2]}–{obs[3]}, duplicate keys={dup}, toc_match={toc_ok}")

    # ---------- 4. analysis_dataset checks ----------
    d = pd.read_csv(S2 / "analysis_dataset.csv", low_memory=False)
    check(d.shape == (692, 89), "analysis_dataset shape (692, 89)", str(d.shape))
    check(int(d.duplicated(["country", "year"]).sum()) == 0, "no duplicate (country, year) in analysis_dataset")
    check((d["year"].min(), d["year"].max()) == (1990, 2025), "year range 1990–2025", f"{d['year'].min()}–{d['year'].max()}")
    check(d["country"].nunique() == 70, "base countries = 70", str(d["country"].nunique()))

    def blk(mask):
        s = d[mask]
        return int(len(s)), int(s["country"].nunique())

    exp_sets = {
        "excluded_anomaly": (7, 5), "analytic_panel": (685, 69), "main_double_reported": (513, 52),
        "sens_explicit_repcomp": (629, 60), "sens_double_compensated": (112, 16), "sens_all_coverage": (685, 69),
        "sens_incl_EX4": (687, 69), "work_denominator_unreliable": (31, 14),
        "double_reported": (520, 54),
    }
    for col, exp in exp_sets.items():
        got = blk(d[col])
        check(got == exp, f"flag {col} -> {exp[0]} country-years / {exp[1]} countries", f"got {got[0]}/{got[1]}")

    rules = d.loc[d["excluded_anomaly"], "anomaly_rule"].str.split("_").str[0].value_counts().to_dict()
    check(rules == {"EX1": 2, "EX4": 2, "EX3": 2, "EX2": 1}, "anomaly rules EX1..EX4 counts", str(rules))
    ex_rows = sorted(zip(d.loc[d["excluded_anomaly"], "country"], d.loc[d["excluded_anomaly"], "year"].astype(int)))
    exp_ex = [("Czechia", 2010), ("El Salvador", 2009), ("El Salvador", 2010), ("Finland", 2009), ("Finland", 2010), ("Slovakia", 2008), ("South Africa", 2024)]
    check(ex_rows == exp_ex, "excluded country-years exactly EX1–EX4 list", str(ex_rows))
    check(d.loc[d["excluded_anomaly"]].shape[0] == 7 and set(d.loc[d["excluded_anomaly"], "analytic_panel"]) == {False}, "EX rows retained in CSV with analytic_panel=False")
    check(json.loads((S2 / "counts_stage2.json").read_text(encoding="utf-8"))["panel"]["excluded_countries_entirely"] == ["South Africa"], "country lost entirely = South Africa")
    check(d["anomaly_rule"].fillna("").eq("").sum() == 685, "685 rows with empty anomaly_rule")

    # main paired and sensitivity samples (model.py paired_mask)
    pm = (~d["both_zero_fatal"]) & (~d["both_zero_nonfatal"]) & d["ratio_fatal"].notna() & d["ratio_nonfatal"].notna()
    main_m = d["main_double_reported"] == True  # noqa: E712
    checks_sets = {
        "main paired": (main_m & pm, (503, 50)),
        "main paired 2010-2025": (main_m & pm & (d["year"] >= 2010), (298, 47)),
        "main raw-positive-only": (main_m & pm & (d["ratio_fatal_raw"].replace([np.inf, -np.inf], np.nan) > 0) & (d["ratio_nonfatal_raw"].replace([np.inf, -np.inf], np.nan) > 0), (489, 47)),
        "wide explicit paired": (d["sens_explicit_repcomp"] & pm, (618, 58)),
        "analytic paired": (d["analytic_panel"] & pm, (671, 67)),
        "EX4 retained & doubleReported paired": (d["sens_incl_EX4"] & d["double_reported"] & pm, (505, 50)),
    }
    for lab, (m, exp) in checks_sets.items():
        got = blk(m)
        check(got == exp, f"sample {lab} -> {exp[0]} / {exp[1]}", f"got {got[0]}/{got[1]}")
    check(int((d["sens_incl_EX4"] & d["double_reported"]).sum()) == 515, "sens_incl_EX4 & double_reported rows = 515")
    check(int(d["sens_incl_EX4"].sum()) == 687, "sens_incl_EX4 rows = 687")
    check(d.loc[d["sens_incl_EX4"]].shape[0] - int((d["sens_incl_EX4"] & d["double_reported"]).sum()) == 172, "EX4-inclusive flag includes 172 non-doubleReported rows (documented)")

    mm = d[main_m]
    check(int(mm["both_zero_fatal"].sum()) == 10 and int(mm["both_zero_nonfatal"].sum()) == 0, "main: both-zero fatal=10, nonfatal=0", f"{int(mm['both_zero_fatal'].sum())}/{int(mm['both_zero_nonfatal'].sum())}")
    check(int(mm["zero_pattern_fatal"].value_counts().get("female_zero", 0)) == 14, "main fatal female_zero = 14")
    zp = {k: int(v) for k, v in d["zero_pattern_fatal"].value_counts().items()}
    check(zp == {"none": 657, "female_zero": 22, "both_zero": 13}, "base zero_pattern_fatal", str(zp))
    zpa = {k: int(v) for k, v in d.loc[d["analytic_panel"], "zero_pattern_fatal"].value_counts().items()}
    check(zpa == {"none": 650, "female_zero": 22, "both_zero": 13}, "analytic zero_pattern_fatal", str(zpa))
    zn = {k: int(v) for k, v in d["zero_pattern_nonfatal"].value_counts().items()}
    check(zn == {"none": 691, "both_zero": 1}, "base zero_pattern_nonfatal", str(zn))
    mzp = {k: int(v) for k, v in mm["zero_pattern_fatal"].value_counts().items()}
    check(mzp == {"none": 489, "female_zero": 14, "both_zero": 10}, "main zero_pattern_fatal", str(mzp))
    check(int(mm["ratio_fatal"].notna().sum()) == 513 and int(mm["ratio_nonfatal"].notna().sum()) == 513, "main smoothed ratios non-missing for all 513 rows")
    check(int(d.loc[d["analytic_panel"], "ratio_fatal"].isna().sum()) == 0 and int(d.loc[d["analytic_panel"], "ratio_nonfatal"].isna().sum()) == 0, "analytic smoothed ratios non-missing for all 685 rows")
    # HA rows: smoothed ratio == (cm+0.5)/(cf+0.5)
    hz = mm[mm["zero_pattern_fatal"] == "female_zero"]
    calc = (hz["cases_fatal_male"].fillna(0.0) + 0.5) / (hz["cases_fatal_female"].fillna(0.0) + 0.5)
    check(bool(np.allclose(calc.astype(float), hz["ratio_fatal"].astype(float))), "main 14 female-zero fatal ratios = (M+0.5)/(F+0.5) with zero-rate missing count -> 0")
    bz = mm[mm["both_zero_fatal"]]
    check(bool(np.allclose(bz["ratio_fatal"].astype(float), 1.0)), "main both-zero fatal smoothed ratios all equal 1.0")
    check(d.loc[d["both_zero_nonfatal"], "ratio_nonfatal"].iloc[0] == 1.0 and d.loc[d["both_zero_nonfatal"], "country"].iloc[0] == "Croatia", "base both-zero nonfatal = Croatia 2009 ratio 1.0")

    # reconciliation statuses vs counts JSON
    for e, exp in [("fatal", {"minor_mismatch": 361, "exact": 154, "missing_work": 118, "severe_mismatch": 29, "missing_counts": 25, "undefined_pub_zero": 5}),
                   ("nonfatal", {"exact": 443, "missing_work": 118, "minor_mismatch": 98, "severe_mismatch": 24, "missing_counts": 9})]:
        got = {str(k): int(v) for k, v in d["recon_status_" + e].value_counts().items()}
        rec = {str(k): int(v) for k, v in cnt["reconciliation"]["by_outcome"][e]["status_both_sex"].items()}
        check(got == exp and rec == exp, f"recon_status_{e} dataset vs JSON", str(got))
    # formula check for one row where computable: rec = cases/(workers_thousands)*100
    okrec = True
    sub = d[d["workers_ref_male_thousands"].notna() & (d["workers_ref_male_thousands"] > 0) & d["cases_fatal_male"].notna()]
    r = (sub["cases_fatal_male"] / sub["workers_ref_male_thousands"] * 100.0 - sub["rec_fatal_Male"]).abs().max()
    okrec = bool(r < 1e-8)
    check(okrec, "recomputed rate formula rec_fatal_Male = cases_fatal_male / workers_ref_male_thousands * 100", f"max abs diff={r:.3g}")
    wr = d.loc[d["work_denominator_unreliable"], "country"].nunique()
    check(int(d["work_denominator_unreliable"].sum()) == 31 and wr == 14, "work_denominator_unreliable = 31 rows / 14 countries", f"{wr} countries")
    check(bool((d["work_denominator_unreliable"] & ~d["analytic_panel"]).sum() == 0), "work_denominator_unreliable never excludes (all are analytic_panel=True)")

    # coverage_pair and coding flags
    cp_a = d.loc[d["analytic_panel"], "coverage_pair"].value_counts().to_dict()
    check(cp_a == {"Reported+Reported": 513, "Compensated+Compensated": 112, "Unspecified_both": 36, "Mixed": 22, "Other_explicit": 2}, "analytic coverage_pair distribution", str(cp_a))
    check(d.loc[main_m, "coverage_pair"].eq("Reported+Reported").all(), "main coverage_pair all Reported+Reported")
    flags = {
        "analytic": (d["analytic_panel"], 297, 39, 232, 38),
        "main": (main_m, 218, 28, 194, 32),
        "main paired": (main_m & pm, 214, 27, 189, 32),
    }
    for lab, (mask, ed, edc, er, erc) in flags.items():
        sub = d[mask]
        gd = (int(sub["denom_same_explicit"].sum()), int(sub.loc[sub["denom_same_explicit"], "country"].nunique()))
        gr = (int(sub["refgroup_same_explicit"].sum()), int(sub.loc[sub["refgroup_same_explicit"], "country"].nunique()))
        check(gd == (ed, edc) and gr == (er, erc), f"{lab} identical-explicit flags", f"denom={gd}, refgroup={gr}")
    bothp = d[main_m & pm]
    gb = (int((bothp["denom_same_explicit"] & bothp["refgroup_same_explicit"]).sum()), int(bothp.loc[bothp["denom_same_explicit"] & bothp["refgroup_same_explicit"], "country"].nunique()))
    check(gb == (27, 8), "main paired both explicit & identical = 27 rows / 8 countries", str(gb))
    # refgroup_same_explicit includes identical other_explicit strings (3 main rows)
    oth = int((mm["refgroup_same_explicit"] & mm["refgroup_code_fatal"].str.startswith("other_explicit:")).sum())
    check(oth == 3, "main refgroup_same_explicit includes 3 identical other_explicit (wage earners) rows", str(oth))

    # coding crosswalks: verify raw->code consistency with the documented rules for observed values
    cov_expect = {
        "fatal": {("Reported injuries", "Reported"): 527, ("Compensated injuries", "Compensated"): 113, ("(missing)", "Unspecified"): 50, ("Nonstandard coverage of occupational injuries", "Other_explicit_nonstandard"): 2},
        "nonfatal": {("Reported injuries", "Reported"): 529, ("Compensated injuries", "Compensated"): 121, ("(missing)", "Unspecified"): 38, ("Nonstandard coverage of occupational injuries", "Other_explicit_nonstandard"): 2, ("Reported injuries in construction projects only", "Other_explicit_reported_restricted"): 2},
    }
    for e in ["fatal", "nonfatal"]:
        ct = {(str(a), str(b)): int(v) for (a, b), v in pd.crosstab(d["cov_raw_" + e].fillna("(missing)"), d["cov_code_" + e]).stack().items() if v > 0}
        check(ct == cov_expect[e], f"raw->cov_code crosswalk {e}", str(ct))
    # denom: every observed raw code contains expected substring / missing -> unspecified
    for e in ["fatal", "nonfatal"]:
        bad = 0
        for raw, code in d[["denom_raw_" + e, "denom_code_" + e]].drop_duplicates().itertuples(index=False, name=None):
            if pd.isna(raw):
                bad += 0 if code == "unspecified" else 1
            else:
                r = str(raw).lower()
                exp = ("workers_employed" if "workers employed" in r else "employees" if "employees" in r else "insured_persons" if "persons insured" in r else "full_time_equivalents" if "full-time equivalents" in r else "workers_exposed_to_risk" if "workers exposed to risk" in r else "other_explicit")
                bad += 0 if code == exp else 1
        check(bad == 0, f"raw->denom_code rule reproduces dataset {e}", f"mismatched distinct pairs={bad}")
    # missing counts in raw notes -> unspecified counts
    for e in ["fatal", "nonfatal"]:
        miss = int(d["cov_raw_" + e].isna().sum())
        check(int((d["cov_code_" + e] == "Unspecified").sum()) == miss, f"{e}: Unspecified count equals missing coverage raw", f"{miss}")

    # ---------- 5. model / robustness JSON consistency ----------
    mj = json.loads((S2 / "模型结果.json").read_text(encoding="utf-8"))
    h1m = mj["H1_paired"]["main"]
    check((h1m["n_pairs"], h1m["n_countries"], h1m["n_fatal_gt_nonfatal"]) == (503, 50, 491), "model H1 main: n_pairs=503, n_countries=50, RoR>1=491", f"{h1m['n_pairs']}/{h1m['n_countries']}/{h1m['n_fatal_gt_nonfatal']}")
    check(abs(h1m["geometric_mean_ror"] - 5.520152211044125) < 1e-12, "model H1 main geometric_mean_ror=5.520152211044125", str(h1m["geometric_mean_ror"]))
    # recompute headline geometric mean directly from dataset main paired
    mp = d[main_m & pm]
    gm = float(np.exp(np.mean(np.log(mp["ratio_of_ratios"].astype(float)))))
    check(abs(gm - h1m["geometric_mean_ror"]) < 1e-10, "recomputed exp(mean ln RoR) from analysis_dataset equals H1 main", f"{gm:.12f}")
    check(int((mp["ratio_of_ratios"] > 1).sum()) == 491, "recomputed main paired RoR>1 count = 491", str(int((mp["ratio_of_ratios"] > 1).sum())))
    bv = {k: v["_meta"]["n_valid"] for k, v in mj["bootstrap"].items()}
    check(all(v == 499 for v in bv.values()) and len(bv) == 4, "all four main bootstrap outputs have 499 valid replicates", str(bv))
    ms = mj["samples"]
    check(ms["main_double_reported"] == {"country_years": 513, "countries": 52, "paired_valid_country_years": 503, "paired_countries": 50}, "model samples.main_double_reported", str(ms["main_double_reported"]))
    check(ms["double_compensated"]["country_years"] == 112 and ms["double_compensated"]["countries"] == 16 and ms["double_compensated"]["paired_valid_country_years"] == 112, "model samples.double_compensated 112/16/112", str(ms["double_compensated"]))
    check(ms["wide_explicit_repcomp"]["country_years"] == 629 and ms["wide_explicit_repcomp"]["paired_valid_country_years"] == 618 and ms["wide_explicit_repcomp"]["paired_countries"] == 58, "model samples.wide_explicit_repcomp 629/618/58", str(ms["wide_explicit_repcomp"]))
    check(ms["analytic_all_coverage"]["paired_valid_country_years"] == 671 and ms["analytic_all_coverage"]["paired_countries"] == 67, "model samples.analytic_all_coverage paired 671/67", str(ms["analytic_all_coverage"]))
    check(ms["incl_EX4_double_reported"]["country_years"] == 515 and ms["incl_EX4_double_reported"]["paired_valid_country_years"] == 505 and ms["incl_EX4_double_reported"]["paired_countries"] == 50, "model samples.incl_EX4_double_reported 515/505/50", str(ms["incl_EX4_double_reported"]))
    check(ms["main_raw_positive_only"] == {"country_years": 489, "countries": 47}, "model samples.main_raw_positive_only 489/47", str(ms["main_raw_positive_only"]))
    check(mj["meta"]["seed"] == 20261218 and mj["meta"]["n_boot_requested"] == 499, "model meta seed=20261218, n_boot=499")
    rj = json.loads((S2 / "稳健性补充结果.json").read_text(encoding="utf-8"))
    sd = rj["H1_same_denominator_and_reference_group"]["same_explicit_denominator"]
    check((sd["n_pairs"], sd["n_countries"]) == (214, 27), "robustness same-explicit-denominator H1 = 214/27", f"{sd['n_pairs']}/{sd['n_countries']}")
    sr = rj["H1_same_denominator_and_reference_group"]["same_explicit_reference_group"]
    check((sr["n_pairs"], sr["n_countries"]) == (189, 32), "robustness same-explicit-reference-group H1 = 189/32", f"{sr['n_pairs']}/{sr['n_countries']}")
    jk = rj["H1_leave_one_country_jackknife"]
    check(abs(jk["geometric_mean_ror_min"] - 5.379482885186496) < 1e-9 and abs(jk["geometric_mean_ror_max"] - 5.726404639496693) < 1e-9, "jackknife geometric mean RoR range 5.37948–5.72640", f"{jk['geometric_mean_ror_min']:.5f}–{jk['geometric_mean_ror_max']:.5f}")
    my3 = rj["A2_minimum_years_countries"]["at_least_3_years"]
    my5 = rj["A2_minimum_years_countries"]["at_least_5_years"]
    check((my3["n_countries_kept"], my3["n_country_years"]) == (38, 485) and (my5["n_countries_kept"], my5["n_country_years"]) == (32, 465), "minimum-years subsets: >=3y 38/485, >=5y 32/465", f"{my3['n_countries_kept']}/{my3['n_country_years']}, {my5['n_countries_kept']}/{my5['n_country_years']}")
    check(abs(rj["H1_leave_one_country_jackknife"]["full"]["geometric_mean_ror"] - h1m["geometric_mean_ror"]) < 1e-10, "robustness full H1 equals model H1 geometric mean")

    # ---------- 5b. obs_status sensitivity (task-37, synced task-40) ----------
    ob = json.loads((S2 / "obs_status敏感性结果.json").read_text(encoding="utf-8"))
    okh = all(ob["meta"]["raw_file_hashes"][iid] == cnt["sources"]["files"][iid]["sha256"] == sha256(pp) for iid, (mid, pp) in idmap.items())
    check(okh and ob["meta"]["analysis_dataset_sha256"] == by_id["analysis_dataset"]["sha256"], "obs_status JSON meta hashes match five raw files + analysis_dataset.csv")
    expected_obs = {"INJ_FATL_SEX_MIG_NB_A": (7, {"Unreliable": 7}), "INJ_NFTL_SEX_MIG_NB_A": (3, {"Break in series": 3}),
                    "INJ_WORK_SEX_MIG_NB_A": (None, {}), "INJ_FATL_SEX_MIG_RT_A": (5, {"Unreliable": 5}), "INJ_NFTL_SEX_MIG_RT_A": (None, {})}
    direct = {}
    for iid, (mid, pp) in idmap.items():
        if "obs_status.label" in pd.read_csv(pp, nrows=0).columns:
            s = pd.read_csv(pp, usecols=["obs_status.label"], low_memory=False)["obs_status.label"]
            direct[iid] = (int(s.notna().sum()), {str(k): int(v) for k, v in s.dropna().value_counts().items()})
        else:
            direct[iid] = (None, {})
    check(direct == expected_obs, "raw files: non-empty obs_status.label rows = 15 total (7 fatal NB Unreliable + 3 nonfatal NB Break in series + 5 fatal RT Unreliable; WORK & nonfatal RT lack column)", str({k: v[0] for k, v in direct.items()}))
    inv = ob["file_inventory"]
    okinv = all(inv[iid].get("n_flagged_rows") == direct[iid][0] and bool(inv[iid]["has_obs_status_column"]) == (direct[iid][0] is not None) for iid in idmap)
    check(okinv, "obs_status JSON file_inventory flagged counts/column presence match raw files")
    det = ob["flagged_rows_detail"]
    check(len(det) == 15 and all((not r["in_analysis_dataset_692"]) and (not r["in_main_double_reported_513"]) and (not r["in_paired_valid_503"]) for r in det), "obs_status detail: 15 flagged rows, all in_* flags false")
    keys692 = set(zip(d["country"], d["year"].astype(int)))
    inter = [(r["ref_area"], int(r["time"])) for r in det if (r["ref_area"], int(r["time"])) in keys692]
    check(len(inter) == 0, "obs_status: flagged (country, year) keys do not intersect the 692 analysis_dataset keys", f"n_intersect={len(inter)}")
    sm = ob["sample_matching_and_exclusion"]
    check(sm["n_flagged_rows_total"] == 15 and sm["n_flagged_rows_in_analysis_dataset_692"] == 0 and sm["n_flagged_rows_in_main_513"] == 0 and sm["n_flagged_rows_in_paired_503"] == 0 and sm["flagged_keys_in_analysis_dataset_692"] == [], "obs_status: 0 flagged rows in 692 / main 513 / paired 503")
    check(d["obs_status_fatal"].isna().all() and d["obs_status_nonfatal"].isna().all(), "analysis_dataset obs_status_fatal/nonfatal all blank in 692 rows (reflect only entered rate-file rows; do not inherit raw NB flags)")
    sens = ob["sensitivity"]
    check(sens["excluded_country_years"] == [] and sens["n_rows_before"] == sens["n_rows_after"] == 692 and sens["n_main_513_before"] == sens["n_main_513_after"] == 513, "obs_status exclusion sensitivity: empty exclusion set; 692->692 and 513->513 unchanged")
    vb = sens["vs_task25_baseline"]
    hh = vb["H1"]
    check(hh["n_pairs_before"] == hh["n_pairs_after"] == 503 and hh["n_countries_before"] == hh["n_countries_after"] == 50 and hh["delta_geometric_mean_ror"] == 0.0 and hh["geometric_mean_ror_before"] == hh["geometric_mean_ror_after"] == h1m["geometric_mean_ror"], "obs_status H1 unchanged: 503/50, geometric mean RoR identical to main model")
    deltas = [abs(float(vv)) for k, v in vb.items() if k != "H1" for kk, vv in v.items() if kk.endswith("_after_minus_baseline") and vv is not None]
    md = max(deltas) if deltas else None
    check(md is not None and md <= 2.3e-14, "obs_status A1/A2 delta vs task-25 baseline <= 2.3e-14", f"max abs delta={md:.3e} over {len(deltas)} terms")
    concl = ob["conclusion"]
    check(concl["flagged_rows_total"] == 15 and concl["flagged_rows_in_base_692"] == 0 and concl["flagged_rows_in_main_513"] == 0 and concl["flagged_rows_in_paired_503"] == 0 and concl["exclusion_set_empty"] is True and concl["need_rerun_main_results"] is False, "obs_status conclusion flags: 15 rows, 0 entered, exclusion set empty, main results need no rerun")
    need = ["manuscript_v04", "manuscript_v03", "obs_status_script", "obs_status_json", "obs_status_report", "obs_status_resolution", "revision_notes_v04", "v04_docx", "v04_pdf", "v04_typeset_report"]
    missing = [m for m in need if m not in by_id]
    check(len(missing) == 0, "manifest includes canonical v0.4, historical v0.3, obs_status files, revision_notes_v04 and review_copy_v04 deliverables", f"missing={missing}")

    # ---------- 6. figures dimensions/bytes ----------
    try:
        from PIL import Image
        for k, v in fs["figures"].items():
            ok = True
            det = ""
            for ext, bkey, ikey in [("png", "png_bytes", "dpi_png"), ("tif", "tif_bytes", "dpi_tif")]:
                p = S3 / "figures" / v[ext]
                if not p.is_file() or p.stat().st_size != v[bkey]:
                    ok = False
                    det += f"{v[ext]} bytes mismatch; "
                    continue
                with Image.open(p) as im:
                    if list(im.size) != list(v["pixels"]):
                        ok = False
                        det += f"{v[ext]} size {im.size} != {v['pixels']}; "
            check(ok, f"figure {k}: PNG/TIF bytes + pixels match figure_sources.json", det or f"{v['pixels']}")
    except ImportError:
        check(False, "Pillow available for figure pixel check", "PIL not importable")

    # ---------- summary ----------
    npass = sum(1 for ok, _, _ in results if ok)
    nfail = len(results) - npass
    print(f"SUMMARY: {npass} passed, {nfail} failed, {len(results)} checks")
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
