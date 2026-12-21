# -*- coding: utf-8 -*-
# task-25 / ilostat-stage2: 正式探索性模型（H1 配对差、H2 面板国家固定效应与 coverage 交互、H3 国家异质性）
# 输入：README 同目录 analysis_dataset.csv（只读，不修改原始数据）
# 输出：模型结果.json（本脚本生成）；模型结果.md 据 JSON 撰写
import os, sys, json, warnings, time
import numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261218
NBOOT = 499
rng_global = np.random.default_rng(SEED)

d = pd.read_csv(os.path.join(HERE, 'analysis_dataset.csv'), low_memory=False)
assert len(d) == 692

def paired_mask(df):
    return (~df['both_zero_fatal']) & (~df['both_zero_nonfatal']) & df['ratio_fatal'].notna() & df['ratio_nonfatal'].notna()

def make_long(df, fcol='ratio_fatal', ncol='ratio_nonfatal', comp_col=None):
    parts = []
    for out, flag, ycol, covcol, bz in [('fatal', 1, fcol, 'cov_code_fatal', 'both_zero_fatal'), ('nonfatal', 0, ncol, 'cov_code_nonfatal', 'both_zero_nonfatal')]:
        p = pd.DataFrame({'country': df['country'].values, 'year': df['year'].values.astype(int), 'outcome': out, 'fatal': float(flag),
                          'y': np.log(df[ycol].values.astype(float)), 'ratio': df[ycol].values.astype(float),
                          'cov_row': df[covcol].values, 'both_zero': df[bz].values})
        if comp_col is not None: p['comp_grp'] = df[comp_col].values.astype(float)
        parts.append(p)
    L = pd.concat(parts, ignore_index=True)
    L['year_c'] = L['year'] - 2010.0
    L['comp_row'] = (L['cov_row'] == 'Compensated').astype(float)
    L['cov_rep'] = (L['cov_row'] == 'Reported').astype(float)
    L['cov_comp'] = (L['cov_row'] == 'Compensated').astype(float)
    L['cid'] = pd.Categorical(L['country']).codes.astype(int)
    L['fatal_x_year_c'] = L['fatal'] * L['year_c']
    L['fatal_x_comp_row'] = L['fatal'] * L['comp_row']
    L['fatal_x_cov_rep'] = L['fatal'] * L['cov_rep']
    L['fatal_x_cov_comp'] = L['fatal'] * L['cov_comp']
    if 'comp_grp' in L.columns: L['fatal_x_comp_grp'] = L['fatal'] * L['comp_grp']
    return L

def tstat(beta, se, G, df=None):
    dfree = G - 1 if df is None else df
    t = beta/se if se > 0 else np.nan
    p = 2*stats.t.sf(abs(t), dfree) if np.isfinite(t) else np.nan
    crit = stats.t.ppf(0.975, dfree)
    return {'beta': float(beta), 'se_cluster': float(se), 't': float(t), 'df': int(dfree), 'p': float(p), 'p_sci': f'{p:.3e}', 'ci_low': float(beta-crit*se), 'ci_high': float(beta+crit*se), 'exp_beta': float(np.exp(beta)), 'pct_change': float(100*(np.exp(beta)-1)), 'exp_ci_low': float(np.exp(beta-crit*se)), 'exp_ci_high': float(np.exp(beta+crit*se))}

def lincomb(res, weights, G):
    names = list(res.params.index); L = np.zeros(len(names))
    for k, w in weights.items(): L[names.index(k)] = w
    est = float(L @ res.params.values); var = float(L @ res.cov_params().values @ L); se = np.sqrt(max(var, 0))
    out = tstat(est, se, G); out['weights'] = weights; out['exp_beta'] = float(np.exp(est)); out['pct_change'] = float(100*(np.exp(est)-1)); out['exp_ci_low'] = float(np.exp(out['ci_low'])); out['exp_ci_high'] = float(np.exp(out['ci_high'])); return out

def within_cr1(y, X, idx_by_c, sample_ids):
    """Country-FE absorbed OLS + CR1 cluster SE; sample_ids: list of country indices (with replacement for bootstrap)."""
    G = len(sample_ids); ys = []; Xs = []; gs = []
    for j, ci in enumerate(sample_ids):
        idx = idx_by_c[ci]; yy = y[idx]; XX = X[idx]
        ys.append(yy - yy.mean()); Xs.append(XX - XX.mean(axis=0)); gs.append(np.full(len(idx), j, dtype=int))
    yd = np.concatenate(ys); Xd = np.concatenate(Xs); gd = np.concatenate(gs); N = len(yd); k = Xd.shape[1]; K = G + k
    XtX_inv = np.linalg.pinv(Xd.T @ Xd)
    beta = XtX_inv @ (Xd.T @ yd); u = yd - Xd @ beta
    meat = np.zeros((k, k))
    for g in range(G):
        m = gd == g; s = Xd[m].T @ u[m]; meat += np.outer(s, s)
    c = (G/(G-1))*((N-1)/(N-K)) if (G > 1 and N > K) else 1.0
    V = XtX_inv @ meat @ XtX_inv * c; se = np.sqrt(np.maximum(np.diag(V), 0))
    return beta, se

def bootstrap_t(L, xcols, key_terms, B=NBOOT, seed=SEED):
    y = L['y'].values.astype(float); X = L[xcols].values.astype(float)
    countries = np.array(sorted(L['country'].unique())); G = len(countries)
    idx_by_c = [np.where(L['country'].values == c)[0] for c in countries]
    base_ids = list(range(G))
    beta_hat, se_hat = within_cr1(y, X, idx_by_c, base_ids)
    key_idx = [xcols.index(t) for t in key_terms]
    rng = np.random.default_rng(seed)
    boots = []; ts = []; valid = 0; attempts = 0
    while valid < B and attempts < B*3:
        attempts += 1; sample_ids = rng.integers(0, G, G).tolist()
        try:
            bb, sb = within_cr1(y, X, idx_by_c, sample_ids)
            if not (np.all(np.isfinite(bb[key_idx])) and np.all(np.isfinite(sb[key_idx])) and np.all(sb[key_idx] > 1e-10)): continue
            boots.append(bb[key_idx]); ts.append((bb[key_idx] - beta_hat[key_idx]) / sb[key_idx]); valid += 1
        except Exception:
            continue
    boots = np.array(boots); ts = np.array(ts)
    out = {}
    for j, term in enumerate(key_terms):
        bhat = beta_hat[key_idx[j]]; shat = se_hat[key_idx[j]]; that = bhat/shat if shat > 0 else np.nan
        tcrit = np.quantile(np.abs(ts[:, j]), 0.95) if valid > 0 else np.nan
        # bootstrap-t 95% CI: beta_hat - q_{.975}(t_b)*se_hat, beta_hat - q_{.025}(t_b)*se_hat
        qlo, qhi = np.quantile(ts[:, j], [0.025, 0.975])
        p_boot = float(np.mean(np.abs(ts[:, j]) >= abs(that))) if valid > 0 else np.nan
        out[term] = {'within_beta': float(bhat), 'within_se_cr1': float(shat), 'n_boot_valid': int(valid), 'boot_beta_mean': float(np.mean(boots[:, j])), 'boot_beta_percentile_ci_low': float(np.quantile(boots[:, j], 0.025)), 'boot_beta_percentile_ci_high': float(np.quantile(boots[:, j], 0.975)), 'boot_t_p_two_sided': p_boot, 'boot_t_ci_low': float(bhat - qhi*shat), 'boot_t_ci_high': float(bhat - qlo*shat), 'boot_t_ci_exp_low': float(np.exp(bhat - qhi*shat)), 'boot_t_ci_exp_high': float(np.exp(bhat - qlo*shat))}
    out['_meta'] = {'B_requested': int(B), 'n_valid': int(valid), 'seed': int(seed), 'xcols': xcols, 'G': int(G)}
    return out

def fit_sm(L, formula, key_terms, combos=None, model_name=''):
    res = smf.ols(formula, data=L).fit(cov_type='cluster', cov_kwds={'groups': L['country'].values, 'use_correction': True})
    G = int(L['country'].nunique())
    out = {'formula': formula, 'n_obs': int(res.nobs), 'n_country_years': int(L[['country','year']].drop_duplicates().shape[0]), 'n_countries': G, 'n_clusters': G, 'r_squared': float(res.rsquared), 'adj_r_squared': float(res.rsquared_adj), 'terms': {}, 'combos': {}}
    for term in key_terms:
        if term in res.params.index:
            out['terms'][term] = tstat(float(res.params[term]), float(res.bse[term]), G)
        else:
            out['terms'][term] = {'error': 'term not found'}
    if combos:
        for nm, wts in combos.items(): out['combos'][nm] = lincomb(res, wts, G)
    return out, res

# =====================================================================
# SAMPLES
# =====================================================================
main = d[d['main_double_reported']].copy(); main_p = main[paired_mask(main)].copy()
comp = d[d['sens_double_compensated']].copy(); comp_p = comp[paired_mask(comp)].copy()
repcomp = d[d['sens_explicit_repcomp']].copy(); repcomp_p = repcomp[paired_mask(repcomp)].copy()
an = d[d['analytic_panel']].copy(); an_p = an[paired_mask(an)].copy()
ex4 = d[d['sens_incl_EX4'] & d['double_reported']].copy(); ex4_p = ex4[paired_mask(ex4)].copy()
main_positive = main_p[(main_p['ratio_fatal_raw'].replace([np.inf,-np.inf], np.nan) > 0) & (main_p['ratio_nonfatal_raw'].replace([np.inf,-np.inf], np.nan) > 0)].copy()
comp_positive = comp_p[(comp_p['ratio_fatal_raw'].replace([np.inf,-np.inf], np.nan) > 0) & (comp_p['ratio_nonfatal_raw'].replace([np.inf,-np.inf], np.nan) > 0)].copy()
main_1025 = main_p[main_p['year'] >= 2010].copy()

# =====================================================================
# H1 paired fatal vs nonfatal (cluster-robust, country aggregated, Wilcoxon)
# =====================================================================
def h1_stats(df, fc='ratio_fatal', nc='ratio_nonfatal', label=''):
    d_i = np.log(df[fc].values.astype(float)) - np.log(df[nc].values.astype(float))
    tmp = pd.DataFrame({'d': d_i, 'country': df['country'].values})
    res = sm.OLS(tmp['d'].values, np.ones((len(tmp), 1))).fit(cov_type='cluster', cov_kwds={'groups': tmp['country'].values, 'use_correction': True})
    G = int(tmp['country'].nunique()); N = len(tmp); beta = float(res.params[0]); se = float(res.bse[0]); st = tstat(beta, se, G)
    # G/(G-1)*(N-1)/(N-1) correction already in statsmodels use_correction=True
    cm = tmp.groupby('country')['d'].mean(); t_cm, p_cm = stats.ttest_1samp(cm.values, 0.0); w_cm = stats.wilcoxon(cm.values, alternative='two-sided'); w_i = stats.wilcoxon(d_i, alternative='two-sided')
    return {'label': label, 'n_pairs': int(N), 'n_countries': G, 'mean_log_ror': beta, 'se_cluster_cr1': se, 't': st['t'], 'df': st['df'], 'p': st['p'], 'p_sci': st['p_sci'], 'ci_low': st['ci_low'], 'ci_high': st['ci_high'], 'geometric_mean_ror': float(np.exp(beta)), 'geometric_mean_ror_ci_low': float(np.exp(st['ci_low'])), 'geometric_mean_ror_ci_high': float(np.exp(st['ci_high'])), 'median_ror': float(np.median(np.exp(d_i))), 'q1_ror': float(np.percentile(np.exp(d_i), 25)), 'q3_ror': float(np.percentile(np.exp(d_i), 75)), 'pct_fatal_gt_nonfatal': float(100*np.mean(d_i > 0)), 'n_fatal_gt_nonfatal': int(np.sum(d_i > 0)), 'wilcoxon_country_year_stat': float(w_i.statistic), 'wilcoxon_country_year_p': float(w_i.pvalue), 'country_equalweight_mean_log_ror': float(cm.mean()), 'country_equalweight_sd': float(cm.std(ddof=1)), 'country_equalweight_geomean_ror': float(np.exp(cm.mean())), 'country_mean_min': float(cm.min()), 'country_mean_max': float(cm.max()), 'country_mean_median': float(cm.median()), 'country_q1': float(np.percentile(cm, 25)), 'country_q3': float(np.percentile(cm, 75)), 'country_t_stat': float(t_cm), 'country_t_p': float(p_cm), 'country_wilcoxon_stat': float(w_cm.statistic), 'country_wilcoxon_p': float(w_cm.pvalue)}

h1 = {}
h1['main'] = h1_stats(main_p, label='主口径 paired（503/50）')
h1['analytic_all'] = h1_stats(an_p, label='全部分析面板 paired（671/67）')
h1['wide_explicit_repcomp'] = h1_stats(repcomp_p, label='宽口径明示 paired（618/58）')
h1['main_raw_positive_only'] = h1_stats(main_positive, fc='ratio_fatal_raw', nc='ratio_nonfatal_raw', label='主口径 raw-positive-only（排除零校正，489/47）')
h1['main_incl_both_zero'] = h1_stats(main, label='主口径含双零行（致死双零比=1，513/52）')
h1['main_incl_EX4'] = h1_stats(ex4_p, label='主口径保留 EX4（505/50）')
h1['main_2010_2025'] = h1_stats(main_1025, label='主口径 2010–2025 paired')
print('H1 done')
for k,v in h1.items(): print(k, v['n_pairs'], v['n_countries'], round(v['mean_log_ror'],4), round(v['se_cluster_cr1'],4), v['p_sci'], round(v['geometric_mean_ror'],3), round(v['pct_fatal_gt_nonfatal'],2))

# =====================================================================
# MODEL A (main paired) + sensitivities
# =====================================================================
def run_A(df, fcol='ratio_fatal', ncol='ratio_nonfatal', label='', include_A3=False, xcols_note=True):
    L = make_long(df, fcol=fcol, ncol=ncol)
    out = {'label': label, 'n_country_years': int(len(df)), 'n_countries': int(df['country'].nunique()), 'n_rows': int(len(L))}
    formula_A1 = 'y ~ fatal + year_c + C(cid)'
    formula_A2 = 'y ~ fatal + year_c + fatal:year_c + C(cid)'
    A1, r1 = fit_sm(L, formula_A1, ['fatal','year_c'])
    A2, r2 = fit_sm(L, formula_A2, ['fatal','year_c','fatal:year_c'], combos={
        'fatal_gap_2010': {'fatal':1.0},
        'nonfatal_annual_log_change': {'year_c':1.0},
        'fatal_annual_log_change': {'year_c':1.0,'fatal:year_c':1.0},
        'differential_annual_log_change_fatal_minus_nonfatal': {'fatal:year_c':1.0},
        'fatal_gap_2025_year_c_15': {'fatal':1.0,'fatal:year_c':15.0},
        'nonfatal_gap_2025_ratio_2010': {'year_c':15.0},
        'fatal_ratio_2025_vs_2010': {'year_c':15.0,'fatal:year_c':15.0}})
    out['A1'] = A1; out['A2'] = A2
    if include_A3:
        formula_A3 = 'y ~ fatal + C(cid) + C(year)'
        A3, r3 = fit_sm(L, formula_A3, ['fatal'])
        # joint Wald test of year dummies (linear restriction all C(year)=0)
        out['A3'] = A3
    # verify within OLS equals statsmodels
    xcols1 = ['fatal','year_c']; yv = L['y'].values.astype(float); Xv = L[xcols1].values.astype(float); countries = np.array(sorted(L['country'].unique())); idx_by_c = [np.where(L['country'].values == c)[0] for c in countries]; bb, ss = within_cr1(yv, Xv, idx_by_c, list(range(len(countries))))
    out['_verify_within_vs_statsmodels_max_abs_beta_diff'] = float(np.max(np.abs(bb - r1.params[xcols1].values))); out['_verify_within_vs_statsmodels_max_abs_se_diff'] = float(np.max(np.abs(ss - r1.bse[xcols1].values)))
    out['_L_xcols_A2'] = ['fatal','year_c','fatal:year_c']
    return out, L

A_main, L_main = run_A(main_p, label='主口径 paired（503/50；1,006 行）', include_A3=True)
A_rawpos, L_rawpos = run_A(main_positive, fcol='ratio_fatal_raw', ncol='ratio_nonfatal_raw', label='敏感性A-raw：主口径 raw-positive-only（489/47）')
A_bothzero, L_bz = run_A(main, label='敏感性A-bz：主口径含双零行（致死比=1；513/52）')
A_ex4, L_ex4 = run_A(ex4_p, label='敏感性A-EX4：保留 EX4 的 doubleReported（505/50）')
A_analytic, L_an = run_A(an_p, label='敏感性A-all：全部分析面板（671/67）')
A_wide, L_wide = run_A(repcomp_p, label='敏感性A-wide：宽口径明示 paired（618/58）')
A_1025, L_1025 = run_A(main_1025, label='敏感性A-2010–2025：主口径限制 2010 年后')
print('Model A done')
print('A1 main fatal', round(A_main['A1']['terms']['fatal']['beta'],4), 'se', round(A_main['A1']['terms']['fatal']['se_cluster'],4), 'p', A_main['A1']['terms']['fatal']['p_sci'], 'year', round(A_main['A1']['terms']['year_c']['beta'],4), A_main['A1']['terms']['year_c']['p_sci'])
print('A2 main fatal', round(A_main['A2']['terms']['fatal']['beta'],4), 'inter', round(A_main['A2']['terms']['fatal:year_c']['beta'],4), 'p', A_main['A2']['terms']['fatal:year_c']['p_sci'], 'se', round(A_main['A2']['terms']['fatal:year_c']['se_cluster'],4))
print('verify A1 within vs sm:', A_main['_verify_within_vs_statsmodels_max_abs_beta_diff'], A_main['_verify_within_vs_statsmodels_max_abs_se_diff'])
print('A3 main fatal', round(A_main['A3']['terms']['fatal']['beta'],4), 'se', round(A_main['A3']['terms']['fatal']['se_cluster'],4), 'p', A_main['A3']['terms']['fatal']['p_sci'])

# =====================================================================
# MODEL B
# =====================================================================
# B1 pooled doubleReported + doubleCompensated, comp_grp
pool_b1 = pd.concat([main_p.assign(comp_grp=0), comp_p.assign(comp_grp=1)], ignore_index=True)
L_B1 = make_long(pool_b1, comp_col='comp_grp')
formula_B1 = 'y ~ fatal + comp_grp + year_c + fatal:year_c + fatal:comp_grp + C(cid)'
B1, rB1 = fit_sm(L_B1, formula_B1, ['fatal','comp_grp','fatal:comp_grp','year_c','fatal:year_c'], combos={
    'fatal_gap_Reported_2010': {'fatal':1.0},
    'fatal_gap_Compensated_2010': {'fatal':1.0,'fatal:comp_grp':1.0},
    'difference_in_fatal_gap_Compensated_minus_Reported': {'fatal:comp_grp':1.0},
    'fatal_gap_Reported_2025': {'fatal':1.0,'fatal:year_c':15.0},
    'fatal_gap_Compensated_2025': {'fatal':1.0,'fatal:comp_grp':1.0,'fatal:year_c':15.0},
    'nonfatal_annual_log_change': {'year_c':1.0},
    'fatal_annual_log_change': {'year_c':1.0,'fatal:year_c':1.0}})
B1['n_country_years'] = int(len(pool_b1)); B1['n_comp_country_years'] = int((pool_b1.comp_grp==1).sum()); B1['n_reported_country_years'] = int((pool_b1.comp_grp==0).sum()); B1['n_countries_both_groups'] = int((pd.concat([main_p.assign(g=0), comp_p.assign(g=1)]).groupby('country')['g'].nunique()>1).sum())

# B2 wide explicit row-level coverage
L_B2 = make_long(repcomp_p)
formula_B2 = 'y ~ fatal + comp_row + year_c + fatal:year_c + fatal:comp_row + C(cid)'
B2, rB2 = fit_sm(L_B2, formula_B2, ['fatal','comp_row','fatal:comp_row','year_c','fatal:year_c'], combos={
    'fatal_gap_Reported_row_2010': {'fatal':1.0},
    'fatal_gap_Compensated_row_2010': {'fatal':1.0,'fatal:comp_row':1.0},
    'difference_in_fatal_gap_Compensated_row_minus_Reported_row': {'fatal:comp_row':1.0},
    'fatal_gap_Reported_row_2025': {'fatal':1.0,'fatal:year_c':15.0},
    'fatal_gap_Compensated_row_2025': {'fatal':1.0,'fatal:comp_row':1.0,'fatal:year_c':15.0},
    'nonfatal_annual_log_change': {'year_c':1.0},
    'fatal_annual_log_change': {'year_c':1.0,'fatal:year_c':1.0}})
B2['n_country_years'] = int(len(repcomp_p)); B2['n_rows_compensated'] = int((L_B2.comp_row==1).sum()); B2['n_rows_reported'] = int((L_B2.comp_row==0).sum())

# B1 sensitivities: raw-positive pooled; incl both-zero pooled; 2010-2025?
pool_b1_pos = pd.concat([main_positive.assign(comp_grp=0), comp_positive.assign(comp_grp=1)], ignore_index=True)
L_B1p = make_long(pool_b1_pos, fcol='ratio_fatal_raw', ncol='ratio_nonfatal_raw', comp_col='comp_grp')
B1_raw, _ = fit_sm(L_B1p, formula_B1, ['fatal','comp_grp','fatal:comp_grp','year_c','fatal:year_c'])
B1_raw['n_country_years'] = int(len(pool_b1_pos)); B1_raw['n_countries'] = int(pool_b1_pos.country.nunique()); B1_raw['label'] = '敏感性B1-raw：双 Reported+双 Compensated 均排除零校正行'
pool_b1_bz = pd.concat([main.assign(comp_grp=0), comp.assign(comp_grp=1)], ignore_index=True)
L_B1bz = make_long(pool_b1_bz, comp_col='comp_grp')
B1_bz, _ = fit_sm(L_B1bz, formula_B1, ['fatal','comp_grp','fatal:comp_grp','year_c','fatal:year_c'])
B1_bz['n_country_years'] = int(len(pool_b1_bz)); B1_bz['n_countries'] = int(pool_b1_bz.country.nunique()); B1_bz['label'] = '敏感性B1-bz：含双零行（致死比=1）'

# B3 supplementary: full analytic panel with row-level coverage categories (Reported, Compensated vs baseline other/unspecified)
L_B3 = make_long(an_p)
formula_B3 = 'y ~ fatal + cov_rep + cov_comp + year_c + fatal:year_c + fatal:cov_rep + fatal:cov_comp + C(cid)'
B3, rB3 = fit_sm(L_B3, formula_B3, ['fatal','cov_rep','cov_comp','fatal:cov_rep','fatal:cov_comp','year_c','fatal:year_c'], combos={
    'fatal_gap_baseline_unspecified_or_other_2010': {'fatal':1.0},
    'fatal_gap_Reported_row_2010': {'fatal':1.0,'fatal:cov_rep':1.0},
    'fatal_gap_Compensated_row_2010': {'fatal':1.0,'fatal:cov_comp':1.0},
    'difference_Reported_vs_baseline': {'fatal:cov_rep':1.0},
    'difference_Compensated_vs_baseline': {'fatal:cov_comp':1.0},
    'difference_Compensated_vs_Reported': {'fatal:cov_comp':1.0,'fatal:cov_rep':-1.0}})
B3['n_country_years'] = int(len(an_p)); B3['n_rows_reported'] = int((L_B3.cov_rep==1).sum()); B3['n_rows_compensated'] = int((L_B3.cov_comp==1).sum()); B3['n_rows_baseline'] = int(((L_B3.cov_rep==0)&(L_B3.cov_comp==0)).sum())
print('Model B done')
print('B1 fatal', round(B1['terms']['fatal']['beta'],4), 'fatal:comp', round(B1['terms']['fatal:comp_grp']['beta'],4), 'se', round(B1['terms']['fatal:comp_grp']['se_cluster'],4), 'p', B1['terms']['fatal:comp_grp']['p_sci'], 'comp_main', round(B1['terms']['comp_grp']['beta'],4))
print('B2 fatal', round(B2['terms']['fatal']['beta'],4), 'fatal:comp_row', round(B2['terms']['fatal:comp_row']['beta'],4), 'se', round(B2['terms']['fatal:comp_row']['se_cluster'],4), 'p', B2['terms']['fatal:comp_row']['p_sci'])
print('B3 terms:', {k: round(v['beta'],4) for k,v in B3['terms'].items()})

# =====================================================================
# BOOTSTRAP key models
# =====================================================================
t0=time.time()
boot = {}
boot['A1_fatal'] = bootstrap_t(L_main, ['fatal','year_c'], ['fatal'], B=NBOOT, seed=SEED+1)
boot['A2_fatal_interaction'] = bootstrap_t(L_main, ['fatal','year_c','fatal_x_year_c'], ['fatal','fatal_x_year_c'], B=NBOOT, seed=SEED+2)
boot['B1_fatal_comp_grp_interaction'] = bootstrap_t(L_B1, ['fatal','comp_grp','year_c','fatal_x_year_c','fatal_x_comp_grp'], ['fatal','fatal_x_comp_grp'], B=NBOOT, seed=SEED+3)
boot['B2_fatal_comp_row_interaction'] = bootstrap_t(L_B2, ['fatal','comp_row','year_c','fatal_x_year_c','fatal_x_comp_row'], ['fatal','fatal_x_comp_row'], B=NBOOT, seed=SEED+4)
A_main['bootstrap'] = boot['A1_fatal']
print('bootstrap done in', round(time.time()-t0,1), 's; valid counts', {k:v['_meta']['n_valid'] for k,v in boot.items()})
for k,v in boot.items():
    print(k, {t: (round(x['boot_t_p_two_sided'],4), round(x['boot_t_ci_low'],4), round(x['boot_t_ci_high'],4)) for t,x in v.items() if t!='_meta'})

# =====================================================================
# H3 country heterogeneity (descriptive, main paired)
# =====================================================================
cm = main_p.groupby('country').agg(n=('year','size'), mean_log_fatal=('log_ratio_fatal','mean'), mean_log_nonfatal=('log_ratio_nonfatal','mean'), mean_log_ror=('log_ratio_of_ratios','mean'), median_ratio_fatal=('ratio_fatal','median'), median_ratio_nonfatal=('ratio_nonfatal','median'), median_ror=('ratio_of_ratios','median')).reset_index()
cm['geomean_ratio_fatal'] = np.exp(cm['mean_log_fatal']); cm['geomean_ratio_nonfatal'] = np.exp(cm['mean_log_nonfatal']); cm['geomean_ror'] = np.exp(cm['mean_log_ror'])
def describe_col(x): return {'min': float(np.min(x)), 'q1': float(np.percentile(x,25)), 'median': float(np.median(x)), 'q3': float(np.percentile(x,75)), 'max': float(np.max(x)), 'mean': float(np.mean(x)), 'sd': float(np.std(x, ddof=1))}
top_bottom = lambda col, asc=False: cm.sort_values(col, ascending=asc).head(5)[['country','n',col,'geomean_ratio_fatal','geomean_ratio_nonfatal','geomean_ror']].to_dict('records') if asc else cm.sort_values(col, ascending=False).head(5)[['country','n',col,'geomean_ratio_fatal','geomean_ratio_nonfatal','geomean_ror']].to_dict('records')
r_f = sm.OLS(np.log(main_p['ratio_fatal'].values.astype(float)), pd.get_dummies(main_p['country']).values.astype(float)).fit().rsquared
r_n = sm.OLS(np.log(main_p['ratio_nonfatal'].values.astype(float)), pd.get_dummies(main_p['country']).values.astype(float)).fit().rsquared
r_r = sm.OLS(main_p['log_ratio_of_ratios'].values.astype(float), pd.get_dummies(main_p['country']).values.astype(float)).fit().rsquared
h3 = {'n_countries': int(len(cm)), 'n_country_years': int(len(main_p)), 'country_mean_ratio_fatal': describe_col(cm['geomean_ratio_fatal']), 'country_mean_ratio_nonfatal': describe_col(cm['geomean_ratio_nonfatal']), 'country_mean_ror': describe_col(cm['geomean_ror']), 'country_mean_ratio_fatal_range': [float(cm['geomean_ratio_fatal'].min()), float(cm['geomean_ratio_fatal'].max())], 'country_mean_ratio_nonfatal_range': [float(cm['geomean_ratio_nonfatal'].min()), float(cm['geomean_ratio_nonfatal'].max())], 'country_mean_ror_range': [float(cm['geomean_ror'].min()), float(cm['geomean_ror'].max())], 'country_mean_ror_min_country': cm.loc[cm['geomean_ror'].idxmin(),'country'], 'country_mean_ror_max_country': cm.loc[cm['geomean_ror'].idxmax(),'country'], 'top5_highest_country_mean_ror': top_bottom('geomean_ror', False), 'top5_lowest_country_mean_ror': top_bottom('geomean_ror', True), 'country_mean_correlation_pearson_log_fatal_vs_log_nonfatal': {'rho': float(stats.pearsonr(cm['mean_log_fatal'], cm['mean_log_nonfatal'])[0]), 'p': float(stats.pearsonr(cm['mean_log_fatal'], cm['mean_log_nonfatal'])[1])}, 'country_mean_correlation_spearman': {'rho': float(stats.spearmanr(cm['mean_log_fatal'], cm['mean_log_nonfatal']).statistic), 'p': float(stats.spearmanr(cm['mean_log_fatal'], cm['mean_log_nonfatal']).pvalue)}, 'variance_explained_by_country_fe_r2_fatal_log_ratio': float(r_f), 'variance_explained_by_country_fe_r2_nonfatal_log_ratio': float(r_n), 'variance_explained_by_country_fe_r2_log_ror': float(r_r), 'region_analysis': '未做：ref_area.label 仅为国名，原始事件表与 analysis_dataset 无 ILO 区域字段；本阶段未外部映射 ILO 区域分类，记为缺口，不用臆测地区分组替代。'}
print('H3 done: fatal range', h3['country_mean_ratio_fatal_range'], 'nonfatal', h3['country_mean_ratio_nonfatal_range'], 'ror', h3['country_mean_ror_range'])

# =====================================================================
# WRITE JSON
# =====================================================================
results = {
  'meta': {'task':'task-25 ILOSTAT 阶段2正式探索建模（探索性/描述性关联）','date':'2026-12-18 (Asia/Shanghai)','agent':'ilostat-stage2','input':'analysis_dataset.csv（692 行，只读；未改动原始数据与 task-24 数据集）','seed': SEED, 'n_boot_requested': NBOOT, 'software':'Python 3.14, numpy, pandas, scipy, statsmodels; OLS + CR1 country cluster SE; pairs cluster bootstrap by country', 'usage_note':'所有结果为探索性描述关联；coverage 混合了报告制度、补偿口径、参考人群与指标定义差异，不是漏报的单一测量，不作因果解释。'},
  'samples': {'main_double_reported': {'country_years': int(len(main)), 'countries': int(main['country'].nunique()), 'paired_valid_country_years': int(len(main_p)), 'paired_countries': int(main_p['country'].nunique())}, 'main_paired_2010_2025': {'country_years': int(len(main_1025)), 'countries': int(main_1025['country'].nunique())}, 'main_raw_positive_only': {'country_years': int(len(main_positive)), 'countries': int(main_positive['country'].nunique())}, 'double_compensated': {'country_years': int(len(comp)), 'countries': int(comp['country'].nunique()), 'paired_valid_country_years': int(len(comp_p)), 'paired_countries': int(comp_p['country'].nunique()), 'paired_raw_positive_country_years': int(len(comp_positive))}, 'wide_explicit_repcomp': {'country_years': int(len(repcomp)), 'countries': int(repcomp['country'].nunique()), 'paired_valid_country_years': int(len(repcomp_p)), 'paired_countries': int(repcomp_p['country'].nunique())}, 'analytic_all_coverage': {'country_years': int(len(an)), 'countries': int(an['country'].nunique()), 'paired_valid_country_years': int(len(an_p)), 'paired_countries': int(an_p['country'].nunique())}, 'incl_EX4_double_reported': {'country_years': int(len(ex4)), 'countries': int(ex4['country'].nunique()), 'paired_valid_country_years': int(len(ex4_p)), 'paired_countries': int(ex4_p['country'].nunique())}, 'B1_pooled_countries': int(pool_b1['country'].nunique()), 'B1_countries_in_both_coverage_groups': int(B1['n_countries_both_groups'])}, 
  'H1_paired': h1,
  'H2_model_A': {'main': A_main, 'sensitivity': {'raw_positive_only': A_rawpos, 'incl_both_zero_as_one': A_bothzero, 'incl_EX4': A_ex4, 'analytic_all_coverage': A_analytic, 'wide_explicit_repcomp': A_wide, 'main_2010_2025': A_1025}},
  'H2_model_B': {'B1_doubleComp_vs_doubleReported': B1, 'B2_wideExplicit_rowCoverage': B2, 'B3_fullAnalytic_rowCoverage': B3, 'sensitivity': {'B1_raw_positive_only': B1_raw, 'B1_incl_both_zero_as_one': B1_bz}},
  'bootstrap': boot,
  'H3_country_heterogeneity': h3,
  'limitations': [
    '全部为探索性、未加权国家—年分析；p 值与 CI 为描述性，不作确证性推断，也未做多重比较校正。',
    '每个国家—年的致死与非致死结局共享同一国家与年份；堆叠模型中同一国家—年出现两行，CR1 仅按国家聚类（允许任意组内相关），t 推断使用 G−1 自由度；配对 bootstrap 以国家为重抽样单位。',
    '年份线性趋势项假设国别内对数性别比随时间线性变化；A3 以年份固定效应作对照；2017/2018 年样本量谷底与近年主口径覆盖变化使趋势估计受样本构成影响。',
    'coverage（Reported/Compensated/未明示）不是随机分配，也不是单一漏报指标；国家固定效应只能吸收不随时间变化的国家差异，无法排除随时间变化的报告强度、经济结构、行业隔离、女性劳动参与等混杂。',
    'INJ_WORK 与已发布率并非在所有行一致（task-24）；本模型使用官方率，未按分母可靠的子集重跑主模型，因为重算只覆盖少数行（致死约 22%）。',
    '未纳入就业/行业结构/女性劳动参与/收入组等协变量；未做地区分层（ref_area.label 无区域字段）。',
    'EX4 的根因未向 ILOSTAT 核实；保留 EX4 的敏感性显示主系数几乎不变。',
    '零值 Haldane–Anscombe 计数校正仅用于女性零值的致死行；raw-positive-only 与含双零行敏感性均显示中位/主系数方向稳定。'
  ]
}
def conv(o):
    if isinstance(o, dict): return {str(k): conv(v) for k,v in o.items()}
    if isinstance(o, (list, tuple)): return [conv(x) for x in o]
    if isinstance(o, (np.floating,)): return float(o)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    return o
with open(os.path.join(HERE, '模型结果.json'), 'w', encoding='utf-8') as f: json.dump(conv(results), f, ensure_ascii=False, indent=1)
print('written 模型结果.json', os.path.getsize(os.path.join(HERE,'模型结果.json')))