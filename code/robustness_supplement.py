# -*- coding: utf-8 -*-
# task-26 / ilostat-stage2: 稳健性补充与对抗审查数值（不覆盖任何既有文件）
# 只读 analysis_dataset.csv 与 模型结果.json；输出 稳健性补充结果.json
import os, sys, json, hashlib, time
import numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm
HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261218
NBOOT = 499
d = pd.read_csv(os.path.join(HERE, 'analysis_dataset.csv'), low_memory=False)
model_res = json.load(open(os.path.join(HERE, '模型结果.json'), encoding='utf-8'))
assert len(d) == 692
assert 'denom_same_explicit' in d.columns and 'denom_code_fatal' in d.columns and 'denom_code_nonfatal' in d.columns

def paired_mask(df):
    return (~df['both_zero_fatal']) & (~df['both_zero_nonfatal']) & df['ratio_fatal'].notna() & df['ratio_nonfatal'].notna()

def h1(df, label='', ratio_cols=('ratio_fatal','ratio_nonfatal')):
    df = df.dropna(subset=list(ratio_cols))
    dd = np.log(df[ratio_cols[0]].values.astype(float)) - np.log(df[ratio_cols[1]].values.astype(float))
    G = int(df['country'].nunique()); n = len(dd)
    if n < 2 or G < 2:
        return {'label': label, 'n_pairs': int(n), 'n_countries': G, 'insufficient': True}
    res = sm.OLS(dd, np.ones((n, 1))).fit(cov_type='cluster', cov_kwds={'groups': df['country'].values, 'use_correction': True})
    beta = float(res.params[0]); se = float(res.bse[0]); dfree = G - 1; t = beta/se; p = 2*stats.t.sf(abs(t), dfree); crit = stats.t.ppf(0.975, dfree)
    ror = np.exp(dd); cm = pd.Series(dd).groupby(df['country'].values).mean()
    w = stats.wilcoxon(dd, alternative='two-sided') if n > 5 else None
    return {'label': label, 'n_pairs': int(n), 'n_countries': G, 'mean_log_ror': beta, 'se_cr1': se, 't': float(t), 'df': int(dfree), 'p': float(p), 'p_sci': f'{p:.3e}', 'ci_log_low': float(beta-crit*se), 'ci_log_high': float(beta+crit*se), 'geometric_mean_ror': float(np.exp(beta)), 'ci_exp_low': float(np.exp(beta-crit*se)), 'ci_exp_high': float(np.exp(beta+crit*se)), 'median_ror': float(np.median(ror)), 'q1_ror': float(np.percentile(ror,25)), 'q3_ror': float(np.percentile(ror,75)), 'n_ror_gt_1': int(np.sum(ror>1)), 'pct_ror_gt_1': float(100*np.mean(ror>1)), 'wilcoxon_p': float(w.pvalue) if w is not None else None, 'country_equalweight_geomean_ror': float(np.exp(cm.mean())), 'country_mean_log_ror_min': float(cm.min()), 'country_mean_log_ror_max': float(cm.max())}

def within_cr1(y, X, idx_by_c, sample_ids):
    G = len(sample_ids); ys=[]; Xs=[]; gs=[]
    for j, ci in enumerate(sample_ids):
        idx = idx_by_c[ci]; yy = y[idx]; XX = X[idx]
        ys.append(yy - yy.mean()); Xs.append(XX - XX.mean(axis=0)); gs.append(np.full(len(idx), j, dtype=int))
    yd = np.concatenate(ys); Xd = np.concatenate(Xs); gd = np.concatenate(gs); N = len(yd); k = Xd.shape[1]; K = G + k
    XtX_inv = np.linalg.pinv(Xd.T @ Xd); beta = XtX_inv @ (Xd.T @ yd); u = yd - Xd @ beta
    meat = np.zeros((k,k))
    for g in range(G):
        m = gd == g; s = Xd[m].T @ u[m]; meat += np.outer(s, s)
    c = (G/(G-1))*((N-1)/(N-K)) if (G>1 and N>K) else 1.0
    V = XtX_inv @ meat @ XtX_inv * c; se = np.sqrt(np.maximum(np.diag(V), 0))
    return beta, se

def make_long(df):
    parts=[]
    for out,flag,ycol in [('fatal',1.0,'ratio_fatal'),('nonfatal',0.0,'ratio_nonfatal')]:
        parts.append(pd.DataFrame({'country':df['country'].values,'year':df['year'].values.astype(int),'outcome':out,'fatal':flag,'y':np.log(df[ycol].values.astype(float)),'ratio':df[ycol].values.astype(float)}))
    L=pd.concat(parts,ignore_index=True); L['year_c']=L['year']-2010.0; L['fatal_x_year_c']=L['fatal']*L['year_c']; return L

def fit_A(df, model='A2'):
    L = make_long(df); y = L['y'].values.astype(float); countries = np.array(sorted(L['country'].unique())); G=len(countries); idx_by_c=[np.where(L['country'].values==c)[0] for c in countries]
    xcols = ['fatal','year_c'] if model=='A1' else ['fatal','year_c','fatal_x_year_c']
    X = L[xcols].values.astype(float); beta, se = within_cr1(y, X, idx_by_c, list(range(G))); dfree=G-1; crit=stats.t.ppf(0.975, dfree)
    out={'model':model,'n_rows':int(len(L)),'n_country_years':int(len(df)),'n_countries':int(G),'terms':{}}
    for i,k in enumerate(xcols):
        t=beta[i]/se[i]; p=2*stats.t.sf(abs(t),dfree); out['terms'][k]={'beta':float(beta[i]),'se_cr1':float(se[i]),'t':float(t),'df':int(dfree),'p':float(p),'p_sci':f'{p:.3e}','ci_low':float(beta[i]-crit*se[i]),'ci_high':float(beta[i]+crit*se[i]),'exp_beta':float(np.exp(beta[i])),'pct_change':float(100*(np.exp(beta[i])-1)),'ci_exp_low':float(np.exp(beta[i]-crit*se[i])),'ci_exp_high':float(np.exp(beta[i]+crit*se[i]))}
    return out, L

def boot_interaction(L, B=NBOOT, seed=SEED+10):
    xcols=['fatal','year_c','fatal_x_year_c']; y=L['y'].values.astype(float); X=L[xcols].values.astype(float); countries=np.array(sorted(L['country'].unique())); G=len(countries); idx_by_c=[np.where(L['country'].values==c)[0] for c in countries]
    beta_hat,se_hat=within_cr1(y,X,idx_by_c,list(range(G))); k=xcols.index('fatal_x_year_c'); rng=np.random.default_rng(seed); tb=[]; bb=[]; valid=0; attempts=0
    while valid<B and attempts<B*3:
        attempts+=1; ids=rng.integers(0,G,G).tolist()
        try:
            b,s=within_cr1(y,X,idx_by_c,ids)
            if not (np.isfinite(b[k]) and np.isfinite(s[k]) and s[k]>1e-10): continue
            bb.append(b[k]); tb.append((b[k]-beta_hat[k])/s[k]); valid+=1
        except Exception: continue
    tb=np.array(tb); bb=np.array(bb); that=beta_hat[k]/se_hat[k]; qlo,qhi=np.quantile(tb,[0.025,0.975]); p=float(np.mean(np.abs(tb)>=abs(that))) if valid else None
    return {'term':'fatal_x_year_c','n_valid':int(valid),'beta_hat':float(beta_hat[k]),'se_hat':float(se_hat[k]),'boot_p_two_sided':p,'boot_t_ci_low':float(beta_hat[k]-qhi*se_hat[k]),'boot_t_ci_high':float(beta_hat[k]-qlo*se_hat[k]),'boot_t_ci_exp_low':float(np.exp(beta_hat[k]-qhi*se_hat[k])),'boot_t_ci_exp_high':float(np.exp(beta_hat[k]-qlo*se_hat[k])),'boot_beta_percentile_ci_low':float(np.quantile(bb,0.025)),'boot_beta_percentile_ci_high':float(np.quantile(bb,0.975))}

# =====================================================================
# 0. column check + sample accounting
# =====================================================================
main = d[d['main_double_reported']].copy(); main_p = main[paired_mask(main)].copy()
col_check = {'required_columns_present': {c: bool(c in d.columns) for c in ['main_double_reported','denom_same_explicit','denom_code_fatal','denom_code_nonfatal','refgroup_same_explicit','refgroup_code_fatal','refgroup_code_nonfatal','both_zero_fatal','both_zero_nonfatal','ratio_fatal','ratio_nonfatal','ratio_fatal_raw','ratio_nonfatal_raw']}, 'main_double_reported_rows': int(len(main)), 'main_double_reported_countries': int(main['country'].nunique()), 'main_paired_valid_rows': int(len(main_p)), 'main_paired_valid_countries': int(main_p['country'].nunique()), 'denom_same_explicit_in_main_rows': int(main['denom_same_explicit'].sum()), 'denom_same_explicit_in_main_countries': int(main.loc[main['denom_same_explicit'],'country'].nunique()), 'denom_same_explicit_in_main_paired_rows': int((main_p['denom_same_explicit']).sum()), 'denom_same_explicit_in_main_paired_countries': int(main_p.loc[main_p['denom_same_explicit'],'country'].nunique()), 'refgroup_same_explicit_in_main_rows': int(main['refgroup_same_explicit'].sum()), 'refgroup_same_explicit_in_main_countries': int(main.loc[main['refgroup_same_explicit'],'country'].nunique()), 'refgroup_same_explicit_in_main_paired_rows': int((main_p['refgroup_same_explicit']).sum()), 'refgroup_same_explicit_in_main_paired_countries': int(main_p.loc[main_p['refgroup_same_explicit'],'country'].nunique()), 'both_zero_fatal_in_main': int(main['both_zero_fatal'].sum()), 'both_zero_nonfatal_in_main': int(main['both_zero_nonfatal'].sum()), 'both_zero_fatal_among_denom_same_explicit_main': int((main['both_zero_fatal'] & main['denom_same_explicit']).sum())}
print('col check:', col_check)

# =====================================================================
# 1. H1 within same explicit denominator / reference-group subsets
# =====================================================================
h1_full = h1(main_p, '主口径 paired（503/50）')
sub_denom = main_p[main_p['denom_same_explicit']].copy()
sub_ref = main_p[main_p['refgroup_same_explicit']].copy()
sub_both = main_p[main_p['denom_same_explicit'] & main_p['refgroup_same_explicit']].copy()
h1_denom = h1(sub_denom, '主口径 paired 且两指标分母明示且相同（denom_same_explicit）')
h1_ref = h1(sub_ref, '主口径 paired 且两指标参考人群明示且相同（refgroup_same_explicit）')
h1_both = h1(sub_both, '主口径 paired 且分母与参考人群均明示且相同')
by_denom = {}
for code in ['employees','insured_persons','workers_employed','full_time_equivalents','workers_exposed_to_risk']:
    s = main_p[(main_p['denom_same_explicit']) & (main_p['denom_code_fatal']==code) & (main_p['denom_code_nonfatal']==code)]
    by_denom[code] = h1(s, f'同明示分母={code}')
    by_denom[code]['years'] = [int(s.year.min()), int(s.year.max())] if len(s) else None
    by_denom[code]['country_list'] = sorted(s.country.unique().tolist())
# also same-denom subset excluding zero-corrected rows (strict positive)
sub_denom_pos = sub_denom[(sub_denom['ratio_fatal_raw'].replace([np.inf,-np.inf],np.nan)>0) & (sub_denom['ratio_nonfatal_raw'].replace([np.inf,-np.inf],np.nan)>0)]
h1_denom_rawpos = h1(sub_denom_pos, ratio_cols=('ratio_fatal_raw','ratio_nonfatal_raw'), label='同明示分母子集 raw-positive-only（去零校正）')
# same denominator + both excluded EX etc already main; report complement for context
comp_denom = main_p[~main_p['denom_same_explicit']]
h1_comp_denom = h1(comp_denom, '主口径 paired 但分母未同时明示或不同（对照）')
print('H1 denom:', h1_denom)
print('H1 by denom:', {k:(v.get('n_pairs'),v.get('n_countries'),v.get('geometric_mean_ror'),v.get('ci_exp_low'),v.get('ci_exp_high'),v.get('pct_ror_gt_1'),v.get('insufficient',False)) for k,v in by_denom.items()})

# =====================================================================
# 2. H1 leave-one-country jackknife
# =====================================================================
full_beta = h1_full['mean_log_ror']; full_geo = h1_full['geometric_mean_ror']
jk_rows=[]
for c in sorted(main_p['country'].unique()):
    sub = main_p[main_p['country']!=c]; r = h1(sub)
    jk_rows.append({'omitted_country': c, 'n_pairs': r['n_pairs'], 'n_countries': r['n_countries'], 'mean_log_ror': r['mean_log_ror'], 'se_cr1': r['se_cr1'], 'geometric_mean_ror': r['geometric_mean_ror'], 'ci_exp_low': r['ci_exp_low'], 'ci_exp_high': r['ci_exp_high'], 'p': r['p'], 'pct_ror_gt_1': r['pct_ror_gt_1'], 'delta_log_ror_vs_full': r['mean_log_ror']-full_beta, 'pct_delta_geo_vs_full': float(100*(r['geometric_mean_ror']/full_geo-1))})
jk = pd.DataFrame(jk_rows).sort_values('geometric_mean_ror')
jackknife_h1 = {'full': h1_full, 'n_omitted': int(len(jk)), 'geometric_mean_ror_min': float(jk['geometric_mean_ror'].min()), 'geometric_mean_ror_min_country_omitted': str(jk.loc[jk['geometric_mean_ror'].idxmin(),'omitted_country']), 'geometric_mean_ror_max': float(jk['geometric_mean_ror'].max()), 'geometric_mean_ror_max_country_omitted': str(jk.loc[jk['geometric_mean_ror'].idxmax(),'omitted_country']), 'mean_log_ror_min': float(jk['mean_log_ror'].min()), 'mean_log_ror_max': float(jk['mean_log_ror'].max()), 'ci_exp_low_min': float(jk['ci_exp_low'].min()), 'ci_exp_low_max': float(jk['ci_exp_low'].max()), 'ci_exp_high_min': float(jk['ci_exp_high'].min()), 'ci_exp_high_max': float(jk['ci_exp_high'].max()), 'p_max': float(jk['p'].max()), 'pct_ror_gt_1_min': float(jk['pct_ror_gt_1'].min()), 'pct_ror_gt_1_max': float(jk['pct_ror_gt_1'].max()), 'most_influential_by_abs_delta': jk.reindex(jk['delta_log_ror_vs_full'].abs().sort_values(ascending=False).index).head(10).to_dict('records'), 'lowest_geo_rows': jk.head(5).to_dict('records'), 'highest_geo_rows': jk.tail(5).to_dict('records')}
print('JK H1:', {k:jackknife_h1[k] for k in ['geometric_mean_ror_min','geometric_mean_ror_min_country_omitted','geometric_mean_ror_max','geometric_mean_ror_max_country_omitted','p_max','pct_ror_gt_1_min','pct_ror_gt_1_max']})
print('JK H1 most influential:', [(r['omitted_country'], round(r['delta_log_ror_vs_full'],4), round(r['geometric_mean_ror'],3)) for r in jackknife_h1['most_influential_by_abs_delta'][:6]])

# =====================================================================
# 3. A2 leave-one-country jackknife + minimum-years countries sensitivities
# =====================================================================
A2_full, L_main = fit_A(main_p,'A2')
int_full = A2_full['terms']['fatal_x_year_c']['beta']; se_full = A2_full['terms']['fatal_x_year_c']['se_cr1']
jk_a2=[]
for c in sorted(main_p['country'].unique()):
    sub=main_p[main_p['country']!=c]; o,_=fit_A(sub,'A2'); it=o['terms']['fatal_x_year_c']
    jk_a2.append({'omitted_country': c, 'n_pairs': int(len(sub)), 'n_countries': int(sub['country'].nunique()), 'fatal_beta': o['terms']['fatal']['beta'], 'year_c_beta': o['terms']['year_c']['beta'], 'interaction_beta': it['beta'], 'interaction_se': it['se_cr1'], 'interaction_p': it['p'], 'interaction_exp': it['exp_beta'], 'interaction_ci_exp_low': it['ci_exp_low'], 'interaction_ci_exp_high': it['ci_exp_high'], 'delta_interaction_vs_full': it['beta']-int_full, 'interaction_pct_change': it['pct_change']})
jka = pd.DataFrame(jk_a2).sort_values('interaction_beta')
jk_a2_summary = {'full_interaction': A2_full['terms']['fatal_x_year_c'], 'n_omitted': int(len(jka)), 'interaction_beta_min': float(jka['interaction_beta'].min()), 'interaction_beta_min_country_omitted': str(jka.loc[jka['interaction_beta'].idxmin(),'omitted_country']), 'interaction_beta_max': float(jka['interaction_beta'].max()), 'interaction_beta_max_country_omitted': str(jka.loc[jka['interaction_beta'].idxmax(),'omitted_country']), 'interaction_se_min': float(jka['interaction_se'].min()), 'interaction_se_max': float(jka['interaction_se'].max()), 'interaction_p_min': float(jka['interaction_p'].min()), 'interaction_p_max': float(jka['interaction_p'].max()), 'n_omissions_p_lt_0.05': int((jka['interaction_p']<0.05).sum()), 'n_omissions_p_lt_0.10': int((jka['interaction_p']<0.10).sum()), 'most_influential_by_abs_delta': jka.reindex(jka['delta_interaction_vs_full'].abs().sort_values(ascending=False).index).head(10).to_dict('records'), 'lowest_rows': jka.head(5).to_dict('records'), 'highest_rows': jka.tail(5).to_dict('records')}
print('JK A2 interaction range:', jk_a2_summary['interaction_beta_min'], jk_a2_summary['interaction_beta_min_country_omitted'], jk_a2_summary['interaction_beta_max'], jk_a2_summary['interaction_beta_max_country_omitted'], 'p<0.05 count', jk_a2_summary['n_omissions_p_lt_0.05'])

minyears = {}
ny = main_p.groupby('country').size()
for k in [3,5]:
    keep = ny[ny>=k].index; sub = main_p[main_p['country'].isin(keep)].copy(); o1,_=fit_A(sub,'A1'); o2,Ls=fit_A(sub,'A2'); b2=boot_interaction(Ls, B=NBOOT, seed=SEED+20+k)
    minyears[f'at_least_{k}_years'] = {'n_countries_kept': int(len(keep)), 'n_countries_dropped': int(main_p['country'].nunique()-len(keep)), 'n_country_years': int(len(sub)), 'years_per_country_min': int(sub.groupby('country').size().min()), 'years_per_country_max': int(sub.groupby('country').size().max()), 'A1': o1, 'A2': o2, 'A2_bootstrap_interaction': b2, 'dropped_countries_years': ny[ny<k].to_dict()}
    print('minyears',k, 'cys',len(sub),'countries',len(keep),'A2 interaction',round(o2['terms']['fatal_x_year_c']['beta'],4), o2['terms']['fatal_x_year_c']['p_sci'], 'boot p', round(b2['boot_p_two_sided'],4), 'fatal exp', round(o2['terms']['fatal']['exp_beta'],3))
# also balanced sensitivity: countries with >=3 years using raw-positive? not needed

# =====================================================================
# 4. Model B interaction CI / minimum detectable effect (read existing model JSON)
# =====================================================================
def mde_block(name, beta, se, df, ci_low, ci_high, exp_ci_low, exp_ci_high, exp_beta):
    mde_log = float((stats.t.ppf(0.975, df) + stats.t.ppf(0.80, df)) * se)
    return {'model': name, 'beta_log': float(beta), 'se': float(se), 'df': int(df), 'ci_log': [float(ci_low), float(ci_high)], 'exp_beta': float(exp_beta), 'pct_point': float(100*(exp_beta-1)), 'ci_exp': [float(exp_ci_low), float(exp_ci_high)], 'ci_pct_low': float(100*(exp_ci_low-1)), 'ci_pct_high': float(100*(exp_ci_high-1)), 'mde_log_80pct_two_sided_alpha_0.05': mde_log, 'mde_exp_factor_80pct': float(np.exp(mde_log)), 'mde_exp_up_pct_80pct': float(100*(np.exp(mde_log)-1)), 'mde_exp_down_pct_80pct': float(100*(np.exp(-mde_log)-1)), 'ci95_excludes_effects_larger_than_exp_low_or_exp_high': [float(exp_ci_low), float(exp_ci_high)]}
B1 = model_res['H2_model_B']['B1_doubleComp_vs_doubleReported']['terms']['fatal:comp_grp']
B2 = model_res['H2_model_B']['B2_wideExplicit_rowCoverage']['terms']['fatal:comp_row']
B3c = model_res['H2_model_B']['B3_fullAnalytic_rowCoverage']['combos']['difference_Compensated_vs_Reported']
mde = {'B1': mde_block('B1 fatal×comp_grp（Compensated−Reported 差距差异）', B1['beta'], B1['se_cluster'], B1['df'], B1['ci_low'], B1['ci_high'], B1['exp_ci_low'], B1['exp_ci_high'], B1['exp_beta']), 'B2': mde_block('B2 fatal×comp_row（Compensated−Reported 差距差异）', B2['beta'], B2['se_cluster'], B2['df'], B2['ci_low'], B2['ci_high'], B2['exp_ci_low'], B2['exp_ci_high'], B2['exp_beta']), 'B3_combo': mde_block('B3 Compensated−Reported 差距差异', B3c['beta'], B3c['se_cluster'], B3c['df'], B3c['ci_low'], B3c['ci_high'], B3c['exp_ci_low'], B3c['exp_ci_high'], B3c['exp_beta']), 'bootstrap_B1': model_res['bootstrap']['B1_fatal_comp_grp_interaction']['fatal_x_comp_grp'], 'bootstrap_B2': model_res['bootstrap']['B2_fatal_comp_row_interaction']['fatal_x_comp_row']}
print('MDE B1:', {k:mde['B1'][k] for k in ['ci_exp','mde_exp_factor_80pct','mde_exp_up_pct_80pct','mde_exp_down_pct_80pct']})
print('MDE B2:', {k:mde['B2'][k] for k in ['ci_exp','mde_exp_factor_80pct','mde_exp_up_pct_80pct','mde_exp_down_pct_80pct']})

# =====================================================================
# 5. extra adversarial checks: denominators / missingness / country concentration
# =====================================================================
# missingness & composition for main
main_p_denom_dist = main_p['denom_same_explicit'].value_counts().to_dict(); main_p_ref_dist = main_p['refgroup_same_explicit'].value_counts().to_dict()
# high-leverage country years share
ys = main_p.groupby('country').size().sort_values(ascending=False)
extra = {'main_paired_years_per_country': {'min': int(ys.min()), 'median': float(ys.median()), 'max': int(ys.max()), 'n_countries_ge3': int((ys>=3).sum()), 'n_countries_ge5': int((ys>=5).sum()), 'top5': ys.head(5).to_dict(), 'bottom5': ys.tail(5).to_dict()}, 'main_denom_same_explicit_paired_dist': {str(k): int(v) for k,v in main_p_denom_dist.items()}, 'main_refgroup_same_explicit_paired_dist': {str(k): int(v) for k,v in main_p_ref_dist.items()}, 'main_denom_code_fatal_dist_all513': {str(k): int(v) for k,v in main['denom_code_fatal'].value_counts().items()}, 'main_denom_code_nonfatal_dist_all513': {str(k): int(v) for k,v in main['denom_code_nonfatal'].value_counts().items()}, 'main_refgroup_code_fatal_dist_all513': {str(k): int(v) for k,v in main['refgroup_code_fatal'].value_counts().items()}, 'main_refgroup_code_nonfatal_dist_all513': {str(k): int(v) for k,v in main['refgroup_code_nonfatal'].value_counts().items()}, 'main_denom_same_explicit_by_code_paired': {c: int(((main_p['denom_same_explicit']) & (main_p['denom_code_fatal']==c)).sum()) for c in ['employees','insured_persons','workers_employed','full_time_equivalents','workers_exposed_to_risk']}, 'main_countries_with_denom_explicit': int(main_p.loc[main_p['denom_same_explicit'],'country'].nunique()), 'main_countries_total': int(main_p['country'].nunique()), 'denom_explicit_subset_country_list': sorted(sub_denom['country'].unique().tolist()), 'main_has_region_field': bool(any('region' in c.lower() for c in d.columns))}
print('extra:', {k:extra[k] for k in ['main_paired_years_per_country','main_denom_code_fatal_dist_all513','main_denom_same_explicit_by_code_paired']})

# =====================================================================
# write JSON
# =====================================================================
out = {'meta': {'task':'task-26 ILOSTAT 稳健性补充与对抗审查（数值部分）','date':'2026-12-18 (Asia/Shanghai)','agent':'ilostat-stage2','inputs':'analysis_dataset.csv（只读）+ 模型结果.json（只读）；未覆盖既有文件','seed':SEED,'n_boot':NBOOT,'software':'Python 3.14, numpy, pandas, scipy, statsmodels; OLS + CR1 country cluster SE; within-country FE check equals task-25'}, 'column_check_and_samples': col_check, 'H1_same_denominator_and_reference_group': {'full_main_paired': h1_full, 'same_explicit_denominator': h1_denom, 'same_explicit_reference_group': h1_ref, 'both_same_explicit_denominator_and_refgroup': h1_both, 'by_same_explicit_denominator_code': by_denom, 'same_denominator_raw_positive_only': h1_denom_rawpos, 'complement_denominator_not_same_explicit_or_unspecified': h1_comp_denom}, 'H1_leave_one_country_jackknife': jackknife_h1, 'A2_leave_one_country_jackknife': jk_a2_summary, 'A2_minimum_years_countries': minyears, 'ModelB_MDE_and_equivalence_bounds': mde, 'adversarial_context_checks': extra, 'review_verdict_short': {'safe_claims': ['主口径内致死性别比高于非致死（H1几何均值RoR约5.5；国家聚类与整群bootstrap稳健）','同明示分母子集与留一国家结果的方向/量级需据本文件数值核对后写入报告','双Compensated与双Reported的致死差距差异未检出，但CI宽不能宣称等效','国家间异质性大且两结局国家均值几乎不相关（描述性）'], 'unsafe_claims': ['不能把coverage系数/交互解释为漏报的因果效应','不能把Compensated等同于报告质量更差','不能由未显著交互宣称两口径等效','不能声称趋势差稳健（2010–2025子样本p=0.273）','不能外推到未覆盖国家或当作真实风险性别差','不能把未校正多重比较的p值当确证性证据'], 'paper_selling_points': ['多国性别分层致死vs非致死并列：同一国家年两结局的强烈分离（RoR约5.5）与国家间低相关','显式编码coverage/分母/参考人群并透明报告缺失与口径不可比（仅明示项编码）','分母/参考人群/留一国家/bootstrap多维稳健性与异常回查（EX1–EX4）构成方法学卖点','将结论定位为监测口径与国家异质性描述，避免把报告制度当漏报因果']}}
def conv(o):
    if isinstance(o, dict): return {str(k): conv(v) for k,v in o.items()}
    if isinstance(o, (list, tuple)): return [conv(x) for x in o]
    if isinstance(o, (np.floating, float)): return None if (np.isnan(o) or np.isinf(o)) else float(o)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    return o
with open(os.path.join(HERE, '稳健性补充结果.json'), 'w', encoding='utf-8') as f: json.dump(conv(out), f, ensure_ascii=False, indent=1)
print('written 稳健性补充结果.json', os.path.getsize(os.path.join(HERE,'稳健性补充结果.json')))