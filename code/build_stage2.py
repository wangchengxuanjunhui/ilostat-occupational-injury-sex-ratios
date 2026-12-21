# -*- coding: utf-8 -*-
# task-24 / ilostat-stage2: 构建阶段2分析数据集（口径编码、分母核对、异常规则、描述性性别比）
# 输入：本目录 raw/ 三份新下载的 ILOSTAT CSV + 阶段1缓存中的两份率文件与 TOC 计数
# 输出：analysis_dataset.csv, 计数 JSON, 补充描述表；所有数字均可由本脚本重算
import os, sys, json, hashlib, re, datetime
import pandas as pd, numpy as np
from scipy import stats as sstats
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'raw')
CACHE = '_src/cluster/paper-radar/_cache'
STAGE1 = os.path.join('论文流水线', '阶段1-ILOSTAT')

def sha256(p):
    h = hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''): h.update(b)
    return h.hexdigest()

def clause(s, key):
    if pd.isna(s): return None
    for part in str(s).split(' | '):
        k,_,v = part.partition(': ')
        if k.strip() == key: return v.strip()
    return None

def cov_code(raw):
    if _isblank(raw): return 'Unspecified'
    r = str(raw).strip()
    if r == 'Reported injuries': return 'Reported'
    if r == 'Compensated injuries': return 'Compensated'
    if r.startswith('Reported injuries'): return 'Other_explicit_reported_restricted'
    if 'onstandard' in r: return 'Other_explicit_nonstandard'
    return 'Other_explicit'

def _isblank(raw):
    return raw is None or (not isinstance(raw,str) and pd.isna(raw))

def denom_code(raw):
    if _isblank(raw): return 'unspecified'
    r = str(raw).lower()
    if 'workers employed' in r: return 'workers_employed'
    if 'employees' in r: return 'employees'
    if 'persons insured' in r: return 'insured_persons'
    if 'full-time equivalents' in r: return 'full_time_equivalents'
    if 'workers exposed to risk' in r: return 'workers_exposed_to_risk'
    return 'other_explicit'

def ref_code(raw):
    if _isblank(raw): return 'unspecified'
    r = str(raw).strip().lower()
    return {'employees':'employees','insured persons':'insured_persons','wage earners':'wage_earners'}.get(r, 'other_explicit:'+str(raw).strip())

def src_code(raw):
    if _isblank(raw): return 'unspecified'
    return str(raw).split(' - ')[0].strip()

# ---------- load
rtf = pd.read_csv(os.path.join(CACHE,'INJ_FATL_SEX_MIG_RT_A.csv'), low_memory=False)
rtn = pd.read_csv(os.path.join(CACHE,'INJ_NFTL_SEX_MIG_RT_A.csv'), low_memory=False)
nbf = pd.read_csv(os.path.join(RAW,'INJ_FATL_SEX_MIG_NB_A.csv'), low_memory=False)
nbn = pd.read_csv(os.path.join(RAW,'INJ_NFTL_SEX_MIG_NB_A.csv'), low_memory=False)
wk  = pd.read_csv(os.path.join(RAW,'INJ_WORK_SEX_MIG_NB_A.csv'), low_memory=False)
toc = pd.read_csv(os.path.join(CACHE,'ilostat_toc.csv'), low_memory=False)
dl = json.load(open(os.path.join(HERE,'download_log.json'), encoding='utf-8'))

# ---------- file-level metadata
file_meta = {}
for iid, df, fn, disp in [('INJ_FATL_SEX_MIG_NB_A', nbf, os.path.join(RAW,'INJ_FATL_SEX_MIG_NB_A.csv'), 'raw/INJ_FATL_SEX_MIG_NB_A.csv'), ('INJ_NFTL_SEX_MIG_NB_A', nbn, os.path.join(RAW,'INJ_NFTL_SEX_MIG_NB_A.csv'), 'raw/INJ_NFTL_SEX_MIG_NB_A.csv'), ('INJ_WORK_SEX_MIG_NB_A', wk, os.path.join(RAW,'INJ_WORK_SEX_MIG_NB_A.csv'), 'raw/INJ_WORK_SEX_MIG_NB_A.csv'), ('INJ_FATL_SEX_MIG_RT_A', rtf, os.path.join(CACHE,'INJ_FATL_SEX_MIG_RT_A.csv'), '_src/cluster/paper-radar/_cache/INJ_FATL_SEX_MIG_RT_A.csv'), ('INJ_NFTL_SEX_MIG_RT_A', rtn, os.path.join(CACHE,'INJ_NFTL_SEX_MIG_RT_A.csv'), '_src/cluster/paper-radar/_cache/INJ_NFTL_SEX_MIG_RT_A.csv')]:
    t = {'id': iid, 'local_path': disp, 'rows': int(len(df)), 'countries': int(df['ref_area.label'].nunique()), 'years': [int(df.time.min()), int(df.time.max())], 'n_years': int(df.time.nunique()), 'obs_missing': int(df.obs_value.isna().sum()), 'obs_zero': int((df.obs_value==0).sum()), 'sex_counts': df['sex.label'].value_counts().to_dict(), 'migrant_counts': df['classif1.label'].value_counts().to_dict(), 'source_labels': int(df['source.label'].nunique())}
    if 'obs_status.label' in df.columns: t['obs_status'] = df['obs_status.label'].fillna('(blank)').value_counts().to_dict()
    else: t['obs_status'] = '(column absent)'
    t['bytes'] = os.path.getsize(fn); t['sha256'] = sha256(fn)
    row = toc[toc['id'].astype(str)==iid] if 'id' in toc.columns else pd.DataFrame()
    if len(row):
        r = row.iloc[0]
        keepc = ['id','indicator.label','unit.label','classif.labels','last.update','n.records','n.ref_area','database']
        t['toc'] = {c: str(r[c]) for c in keepc if c in toc.columns}
        t['toc_rows_match'] = str(int(r['n.records'])) == str(int(len(df))) if 'n.records' in toc.columns else None
        t['toc_ref_area_match'] = str(int(r['n.ref_area'])) == str(int(df['ref_area.label'].nunique())) if 'n.ref_area' in toc.columns else None
    file_meta[iid] = t
print('TOC columns', list(toc.columns)[:12])
for k,v in file_meta.items(): print(k, v['rows'], v['countries'], v['years'], 'toc_match', v.get('toc_rows_match'), v.get('toc_ref_area_match'), 'missing', v['obs_missing'], 'zero', v['obs_zero'])
print('TOC match flags NB fatal:', file_meta['INJ_FATL_SEX_MIG_NB_A'].get('toc_rows_match'), file_meta['INJ_FATL_SEX_MIG_NB_A'].get('toc_ref_area_match'))

# ---------- wide builders
MIG = 'Migrant status: Total'
def wide_vals(df):
    s = df[df['classif1.label']==MIG]
    w = s.pivot_table(index=['ref_area.label','time'], columns='sex.label', values='obs_value', aggfunc='first').reset_index()
    for c in ['Total','Male','Female']:
        if c not in w.columns: w[c] = np.nan
    return w[['ref_area.label','time','Total','Male','Female']]

wf, wn = wide_vals(rtf), wide_vals(rtn)
j = wf.merge(wn, on=['ref_area.label','time'], how='inner', suffixes=('_f','_n'))
j = j.dropna(subset=['Male_f','Female_f','Male_n','Female_n']).sort_values(['ref_area.label','time']).reset_index(drop=True)
print('RT joint base rows', len(j), 'countries', j['ref_area.label'].nunique())
for c in ['Male_f','Female_f','Total_f','Male_n','Female_n','Total_n']: j[c] = pd.to_numeric(j[c], errors='coerce')

# attach NB counts
def attach(j, w, suf):
    w2 = w.copy(); w2.columns = ['ref_area.label','time'] + [f'{c}_{suf}' for c in ['Total','Male','Female']]
    return j.merge(w2, on=['ref_area.label','time'], how='left')
j = attach(j, wide_vals(nbf), 'nbF'); j = attach(j, wide_vals(nbn), 'nbN'); j = attach(j, wide_vals(wk), 'wk')
for c in [c for c in j.columns if c.endswith(('_nbF','_nbN','_wk'))]: j[c] = pd.to_numeric(j[c], errors='coerce')

# attach note-derived fields from the Male rate rows (within joint panel M/F notes verified identical)
def note_tbl(df, pre, outcome):
    s = df[(df['classif1.label']==MIG) & (df['sex.label']=='Male')].copy()
    out = pd.DataFrame({'ref_area.label': s['ref_area.label'].values, 'time': s['time'].values})
    ni = s['note_indicator.label']; ns = s['note_source.label']
    out[f'cov_raw_{pre}'] = [clause(v,'Coverage of occupational injuries') for v in ni]
    out[f'denom_raw_{pre}'] = [clause(v,'Type of rate') for v in ni]
    out[f'typecases_raw_{pre}'] = [clause(v,'Type of cases of occupational injuries') for v in ni]
    out[f'deathwin_raw_{pre}'] = [clause(v,'Time period for occurrence of death') for v in ni]
    out[f'minabsence_raw_{pre}'] = [clause(v,'Minimum period of absence from work') for v in ni]
    out[f'refgroup_raw_{pre}'] = [clause(v,'Reference group coverage') for v in ns]
    out[f'refperiod_raw_{pre}'] = [clause(v,'Data reference period') for v in ns]
    out[f'source_{pre}'] = s['source.label'].values
    out[f'obs_status_{pre}'] = (s['obs_status.label'].values if 'obs_status.label' in s.columns else np.nan)
    out[f'note_indicator_present_{pre}'] = ni.notna().values
    out[f'note_source_present_{pre}'] = ns.notna().values
    return out
nf = note_tbl(rtf,'fatal','fatal'); nn = note_tbl(rtn,'nonfatal','nonfatal')
j = j.merge(nf, on=['ref_area.label','time'], how='left').merge(nn, on=['ref_area.label','time'], how='left')
assert len(j)==692, len(j)

# sex-identical notes within joint panel
sex_note_check = {}
for nm,df in [('fatal',rtf),('nonfatal',rtn)]:
    s = df[(df['classif1.label']==MIG) & (df['sex.label'].isin(['Male','Female']))].copy()
    keys = set(zip(j['ref_area.label'], j['time']))
    s = s[[(a,t) in keys for a,t in zip(s['ref_area.label'], s['time'])]]
    for fld in ['note_indicator.label','note_source.label','source.label']:
        p = s.pivot_table(index=['ref_area.label','time'], columns='sex.label', values=fld, aggfunc='first')
        d = int((p['Male'].fillna('∅')!=p['Female'].fillna('∅')).sum()) if 'Female' in p.columns else -1
        sex_note_check[f'{nm}|{fld}|n_pairs'] = int(len(p)); sex_note_check[f'{nm}|{fld}|differ'] = d
print('sex note check:', sex_note_check)

# codes
for pre in ['fatal','nonfatal']:
    j[f'cov_code_{pre}'] = [cov_code(v) if pd.notna(v) else 'Unspecified' for v in j[f'cov_raw_{pre}']]
    j[f'denom_code_{pre}'] = [denom_code(v) for v in j[f'denom_raw_{pre}']]
    j[f'refgroup_code_{pre}'] = [ref_code(v) for v in j[f'refgroup_raw_{pre}']]
    j[f'source_code_{pre}'] = [src_code(v) for v in j[f'source_{pre}']]
print('coverage raw fatal:', j['cov_raw_fatal'].fillna('(missing)').value_counts().to_dict())
print('coverage raw nonfatal:', j['cov_raw_nonfatal'].fillna('(missing)').value_counts().to_dict())
print('denom raw fatal:', j['denom_raw_fatal'].fillna('(missing)').value_counts().to_dict())
print('denom raw nonfatal:', j['denom_raw_nonfatal'].fillna('(missing)').value_counts().to_dict())
print('refgroup raw fatal:', j['refgroup_raw_fatal'].fillna('(missing)').value_counts().to_dict())
print('refgroup raw nonfatal:', j['refgroup_raw_nonfatal'].fillna('(missing)').value_counts().to_dict())

# coverage pair
def cov_pair(a,b):
    if a=='Reported' and b=='Reported': return 'Reported+Reported'
    if a=='Compensated' and b=='Compensated': return 'Compensated+Compensated'
    if a=='Unspecified' and b=='Unspecified': return 'Unspecified_both'
    if a.startswith('Other') and b.startswith('Other'): return 'Other_explicit'
    return 'Mixed'
j['coverage_pair'] = [cov_pair(a,b) for a,b in zip(j['cov_code_fatal'], j['cov_code_nonfatal'])]
j['double_reported'] = (j['cov_code_fatal']=='Reported') & (j['cov_code_nonfatal']=='Reported')
j['both_explicit_rep_or_comp'] = j['cov_code_fatal'].isin(['Reported','Compensated']) & j['cov_code_nonfatal'].isin(['Reported','Compensated'])
j['denom_same_explicit'] = (j['denom_code_fatal']==j['denom_code_nonfatal']) & (~j['denom_code_fatal'].isin(['unspecified','other_explicit']))
j['refgroup_same_explicit'] = (j['refgroup_code_fatal']==j['refgroup_code_nonfatal']) & (j['refgroup_code_fatal']!='unspecified')

# reconciliation: recomputed rate = cases / (thousands*1000) * 1e5 = cases / thousands * 100
for e,(cn,rt) in {'fatal':('nbF','f'),'nonfatal':('nbN','n')}.items():
    for sx in ['Male','Female','Total']:
        j[f'rec_{e}_{sx}'] = j[f'{sx}_{cn}'] / j[f'{sx}_wk'] * 100
        with np.errstate(divide='ignore', invalid='ignore'):
            j[f'recon_ratio_{e}_{sx}'] = j[f'rec_{e}_{sx}'] / j[f'{sx}_{rt}']
    def stat(row):
        rm, rf = row[f'recon_ratio_{e}_Male'], row[f'recon_ratio_{e}_Female']
        if pd.isna(row[f'Male_wk']) or pd.isna(row[f'Female_wk']) or row[f'Male_wk']<=0 or row[f'Female_wk']<=0: return 'missing_work'
        if pd.isna(row[f'Male_{cn}']) or pd.isna(row[f'Female_{cn}']): return 'missing_counts'
        vals = [v for v in (rm, rf) if pd.notna(v)]
        if not vals: return 'undefined_pub_zero'
        if pd.notna(rm) and pd.notna(rf) and abs(rm-1)<=0.005 and abs(rf-1)<=0.005: return 'exact'
        if any(v < 0.5 or v > 2 for v in vals): return 'severe_mismatch'
        return 'minor_mismatch'
    j[f'recon_status_{e}'] = j.apply(stat, axis=1)
    print('recon', e, j[f'recon_status_{e}'].value_counts().to_dict())

# anomaly rules
j['anomaly_rule'] = ''
j.loc[(j['ref_area.label']=='Finland') & (j['time'].isin([2009,2010])), 'anomaly_rule'] = 'EX1_rate_inflated_100x_work_denominator_scale_error'
j.loc[(j['ref_area.label']=='South Africa') & (j['time']==2024), 'anomaly_rule'] = 'EX2_fatal_rate_irreconcilable_with_counts_denominator_and_sex_reversal'
j.loc[(j['ref_area.label']=='El Salvador') & (j['time'].isin([2009,2010])), 'anomaly_rule'] = 'EX3_rate_deflated_100x_vs_counts_over_denominator_both_outcomes'
j.loc[((j['ref_area.label']=='Czechia') & (j['time']==2010)) | ((j['ref_area.label']=='Slovakia') & (j['time']==2008)), 'anomaly_rule'] = 'EX4_fatal_female_rate_irreconcilable_while_published_total_matches_counts'
j['excluded_anomaly'] = j['anomaly_rule']!=''
j['work_denominator_unreliable'] = (~j['excluded_anomaly']) & ((j['recon_status_fatal']=='severe_mismatch') | (j['recon_status_nonfatal']=='severe_mismatch'))
j['analytic_panel'] = ~j['excluded_anomaly']
j['sens_incl_EX4'] = ~j['anomaly_rule'].str.startswith(('EX1','EX2','EX3'))
j['main_double_reported'] = j['analytic_panel'] & j['double_reported']
j['sens_explicit_repcomp'] = j['analytic_panel'] & j['both_explicit_rep_or_comp']
j['sens_all_coverage'] = j['analytic_panel']
j['sens_double_compensated'] = j['analytic_panel'] & (j['cov_code_fatal']=='Compensated') & (j['cov_code_nonfatal']=='Compensated')

# sex ratios + zero handling (Haldane-Anscombe on NB counts when a sex rate is zero)
def add_ratio(j, e):
    rt = 'f' if e=='fatal' else 'n'; cn = 'nbF' if e=='fatal' else 'nbN'
    m = j[f'Male_{rt}']; f = j[f'Female_{rt}']
    raw = np.where(f>0, m/f, np.where((f==0)&(m>0), np.inf, np.nan))
    j[f'ratio_{e}_raw'] = raw
    pattern = np.where((m==0)&(f==0), 'both_zero', np.where((m>0)&(f==0), 'female_zero', np.where((m==0)&(f>0), 'male_zero', 'none')))
    j[f'zero_pattern_{e}'] = pattern
    meth=[]; ratio=[]
    for i in j.index:
        if pattern[i]=='none':
            meth.append('raw'); ratio.append(raw[i]); continue
        cm, cf = j.at[i,f'Male_{cn}'], j.at[i,f'Female_{cn}']
        if pd.isna(cm) and m[i]==0: cm = 0.0
        if pd.isna(cf) and f[i]==0: cf = 0.0
        if pd.isna(cm) or pd.isna(cf):
            meth.append('haldane_anscombe_counts'); ratio.append(np.nan); continue
        meth.append('haldane_anscombe_counts'); ratio.append((cm+0.5)/(cf+0.5))
    j[f'ratio_{e}'] = ratio; j[f'ratio_method_{e}'] = meth
    j[f'log_ratio_{e}'] = np.log(j[f'ratio_{e}'])
    j[f'both_zero_{e}'] = pattern=='both_zero'
for e in ['fatal','nonfatal']: add_ratio(j, e)
j['ratio_of_ratios'] = j['ratio_fatal'] / j['ratio_nonfatal']
j['log_ratio_of_ratios'] = np.log(j['ratio_of_ratios'])
print('zero patterns fatal', j['zero_pattern_fatal'].value_counts().to_dict(), '| nonfatal', j['zero_pattern_nonfatal'].value_counts().to_dict())
print('HA missing:', j.loc[j['ratio_fatal'].isna(), ['ref_area.label','time','Male_f','Female_f','Male_nbF','Female_nbF']].to_string(index=False) if j['ratio_fatal'].isna().any() else 'none fatal', '| nf', int(j['ratio_nonfatal'].isna().sum()))
print('zero-corrected rows fatal:', j.loc[(j['zero_pattern_fatal']!='none') & (~j['both_zero_fatal']) , ['ref_area.label','time','zero_pattern_fatal','Male_f','Female_f','Male_nbF','Female_nbF','ratio_fatal']].to_string(index=False))
print('both zero fatal rows:', j.loc[j['both_zero_fatal'], ['ref_area.label','time']].to_dict('records'))
print('both zero nonfatal rows:', j.loc[j['both_zero_nonfatal'], ['ref_area.label','time']].to_dict('records'))
print('anomaly rows:'); print(j[j['excluded_anomaly']][['ref_area.label','time','anomaly_rule','cov_code_fatal','cov_code_nonfatal','Male_f','Female_f','Total_f','Male_n','Female_n','Total_n','Male_nbF','Female_nbF','Male_nbN','Female_nbN','Male_wk','Female_wk','Total_wk','recon_ratio_fatal_Male','recon_ratio_fatal_Female','recon_ratio_nonfatal_Male','recon_ratio_nonfatal_Female','recon_status_fatal','recon_status_nonfatal']].round(4).to_string())
j.to_pickle(os.path.join(HERE,'_stage2_j.pkl'))
print('saved pickle')

# =====================================================================
# PART 3: outputs, tables, counts JSON
# =====================================================================
def cnt_tuple(df): return {'country_years': int(len(df)), 'countries': int(df['ref_area.label'].nunique())}

# ---- tables helpers
def summ(df, e):
    d = df[(~df[f'both_zero_{e}']) & df[f'ratio_{e}'].notna()].copy()
    x = d[f'ratio_{e}'].astype(float)
    rawpos = d[f'ratio_{e}_raw'].replace([np.inf,-np.inf], np.nan).dropna().astype(float)
    return {'n_rows': int(len(df)), 'n_countries': int(df['ref_area.label'].nunique()), 'n_ratio': int(len(x)), 'n_zero_corrected': int((d[f'zero_pattern_{e}']!='none').sum()), 'n_both_zero_excluded': int(df[f'both_zero_{e}'].sum()), 'median': float(np.median(x)), 'q1': float(np.percentile(x,25)), 'q3': float(np.percentile(x,75)), 'geo_mean': float(np.exp(np.mean(np.log(x)))), 'mean_log_ratio': float(np.mean(np.log(x))), 'n_below_1': int((x<1).sum()), 'pct_below_1': float(100*(x<1).mean()), 'min': float(x.min()), 'max': float(x.max()), 'raw_positive_only_n': int(len(rawpos)), 'raw_positive_only_median': float(np.median(rawpos)) if len(rawpos) else None, 'raw_positive_only_q1': float(np.percentile(rawpos,25)) if len(rawpos) else None, 'raw_positive_only_q3': float(np.percentile(rawpos,75)) if len(rawpos) else None}

# overall summary by population
pop_defs = [('analytic_all','全部分析面板（排除异常后，不限 coverage）','analytic_panel'), ('main_double_reported','主口径：致死与非致死均为 Reported injuries','main_double_reported'), ('sens_explicit_reported_or_compensated','敏感性1：两指标均为明示的 Reported 或 Compensated','sens_explicit_repcomp'), ('double_compensated_only','敏感性/描述：两指标均为 Compensated injuries','sens_double_compensated'), ('sens_incl_EX4','敏感性2：仅排除 EX1–EX3，保留 EX4 两个国家—年','sens_incl_EX4')]
rows = []
for key,label,col in pop_defs:
    d = j[j[col]]
    for e in ['fatal','nonfatal']:
        s = summ(d, e); rows.append({'population': key, 'label': label, 'outcome': e, **s})
tab_overall = pd.DataFrame(rows)
tab_overall.to_csv(os.path.join(HERE,'table_sex_ratio_overall.csv'), index=False, encoding='utf-8-sig')
print(tab_overall[['population','outcome','n_rows','n_ratio','median','q1','q3','geo_mean','n_below_1','n_zero_corrected','n_both_zero_excluded']].round(3).to_string(index=False))

# coverage distribution (base vs analytic vs main)
covdist = {}
for nm, df in [('base_joint', j), ('analytic_panel', j[j.analytic_panel]), ('main_double_reported', j[j.main_double_reported]), ('sens_explicit_repcomp', j[j.sens_explicit_repcomp])]:
    g = df.groupby('coverage_pair').agg(country_years=('time','size'), countries=('ref_area.label','nunique'))
    covdist[nm] = {idx: {'country_years': int(r.country_years), 'countries': int(r.countries)} for idx,r in g.iterrows()}
print('coverage distribution:', json.dumps(covdist, ensure_ascii=False))

# table by coverage pair on analytic panel
rows=[]
for cp in ['Reported+Reported','Compensated+Compensated','Mixed','Unspecified_both','Other_explicit']:
    d = j[j.analytic_panel & (j.coverage_pair==cp)]
    if len(d)==0: continue
    rec = {'coverage_pair': cp, 'n_rows': int(len(d)), 'n_countries': int(d['ref_area.label'].nunique())}
    for e in ['fatal','nonfatal']:
        s = summ(d, e); rec.update({f'{e}_{k}': v for k,v in s.items() if k not in ('n_rows','n_countries')})
    rows.append(rec)
tab_cov = pd.DataFrame(rows)
tab_cov.to_csv(os.path.join(HERE,'table_sex_ratio_by_coverage.csv'), index=False, encoding='utf-8-sig')
print(tab_cov[['coverage_pair','n_rows','n_countries','fatal_n_ratio','fatal_median','fatal_q1','fatal_q3','fatal_geo_mean','fatal_n_below_1','nonfatal_n_ratio','nonfatal_median','nonfatal_q1','nonfatal_q3','nonfatal_geo_mean','nonfatal_n_below_1']].round(3).to_string(index=False))

# by year: coverage + sex ratio
rows_cov=[]; rows_yr=[]
for y in sorted(j.time.unique()):
    base_y = j[j.time==y]; an_y = base_y[base_y.analytic_panel]; m_y = base_y[base_y.main_double_reported]
    cp = an_y.coverage_pair.value_counts().to_dict() if len(an_y) else {}
    rows_cov.append({'year': int(y), 'n_base_joint': int(len(base_y)), 'n_excluded_anomaly': int((~base_y.analytic_panel).sum()), 'n_analytic_valid': int(len(an_y)), 'n_countries_analytic': int(an_y['ref_area.label'].nunique()), 'n_main_double_reported': int(len(m_y)), 'n_countries_main': int(m_y['ref_area.label'].nunique()), 'n_double_compensated': int(cp.get('Compensated+Compensated',0)), 'n_reported_or_compensated_both': int(an_y.both_explicit_rep_or_comp.sum()), 'n_unspecified_both': int(cp.get('Unspecified_both',0)), 'n_mixed': int(cp.get('Mixed',0)), 'n_other_explicit': int(cp.get('Other_explicit',0)), 'pct_main_double_reported': float(100*len(m_y)/len(an_y)) if len(an_y) else None})
    for pop,col in [('main_double_reported','main_double_reported'),('analytic_all','analytic_panel')]:
        d = j[j[col] & (j.time==y)]
        if len(d)==0: continue
        sf, sn = summ(d,'fatal'), summ(d,'nonfatal')
        valid_pair = d[(~d.both_zero_fatal)&(~d.both_zero_nonfatal)&d.ratio_fatal.notna()&d.ratio_nonfatal.notna()]
        rows_yr.append({'population': pop, 'year': int(y), 'n_country_years': int(len(d)), 'n_countries': int(d['ref_area.label'].nunique()), 'fatal_n_ratio': sf['n_ratio'], 'fatal_median': sf['median'], 'fatal_q1': sf['q1'], 'fatal_q3': sf['q3'], 'nonfatal_n_ratio': sn['n_ratio'], 'nonfatal_median': sn['median'], 'nonfatal_q1': sn['q1'], 'nonfatal_q3': sn['q3'], 'paired_n': int(len(valid_pair)), 'median_ratio_of_ratios': float(np.median(valid_pair['ratio_of_ratios'])) if len(valid_pair) else None})
tab_cov_year = pd.DataFrame(rows_cov); tab_year = pd.DataFrame(rows_yr)
tab_cov_year.to_csv(os.path.join(HERE,'table_coverage_by_year.csv'), index=False, encoding='utf-8-sig')
tab_year.to_csv(os.path.join(HERE,'table_sex_ratio_by_year.csv'), index=False, encoding='utf-8-sig')
print('--- coverage by year 2010-2025 (analytic)'); print(tab_cov_year[tab_cov_year.year.between(2010,2025)].round(1).to_string(index=False))
print('--- sex ratio by year MAIN 2010-2025'); print(tab_year[(tab_year.population=='main_double_reported')&(tab_year.year.between(2000,2025))].round(2).to_string(index=False))

# paired fatal vs nonfatal stats
def paired_stats(df, label, use_smooth=True):
    d = df[(~df.both_zero_fatal)&(~df.both_zero_nonfatal)].copy()
    if use_smooth: d = d[d.ratio_fatal.notna() & d.ratio_nonfatal.notna()]; a=d.ratio_fatal.astype(float); b=d.ratio_nonfatal.astype(float)
    else:
        d = d[d.ratio_fatal_raw.replace([np.inf,-np.inf],np.nan).notna() & d.ratio_nonfatal_raw.replace([np.inf,-np.inf],np.nan).notna()].copy()
        d['ratio_fatal_raw']=d.ratio_fatal_raw.astype(float); d['ratio_nonfatal_raw']=d.ratio_nonfatal_raw.astype(float); a=d.ratio_fatal_raw; b=d.ratio_nonfatal_raw
    la, lb = np.log(a), np.log(b); diff = la-lb; ror = a/b
    w = sstats.wilcoxon(diff, alternative='two-sided') if len(diff)>0 else None
    rho, p = sstats.spearmanr(a,b); rhol, pl = sstats.spearmanr(la,lb)
    return {'label': label, 'n_pairs': int(len(d)), 'n_countries': int(d['ref_area.label'].nunique()), 'median_fatal_ratio': float(np.median(a)), 'median_nonfatal_ratio': float(np.median(b)), 'median_ratio_of_ratios': float(np.median(ror)), 'q1_ratio_of_ratios': float(np.percentile(ror,25)), 'q3_ratio_of_ratios': float(np.percentile(ror,75)), 'geometric_mean_ratio_of_ratios': float(np.exp(np.mean(diff))), 'mean_log_diff': float(np.mean(diff)), 'n_fatal_gt_nonfatal': int((diff>0).sum()), 'pct_fatal_gt_nonfatal': float(100*(diff>0).mean()), 'wilcoxon_stat': float(w.statistic), 'wilcoxon_p': float(w.pvalue), 'spearman_rho': float(rho), 'spearman_p': float(p), 'spearman_log_rho': float(rhol), 'spearman_log_p': float(pl)}
prows=[]
prows.append(paired_stats(j[j.analytic_panel], 'analytic_all'))
prows.append(paired_stats(j[j.main_double_reported], 'main_double_reported'))
prows.append(paired_stats(j[j.sens_explicit_repcomp], 'sens_explicit_reported_or_compensated'))
for cp in ['Reported+Reported','Compensated+Compensated','Mixed','Unspecified_both']:
    prows.append(paired_stats(j[j.analytic_panel & (j.coverage_pair==cp)], 'coverage:'+cp))
prows.append(paired_stats(j[j.main_double_reported], 'main_double_reported|raw_positive_only_sensitivity', use_smooth=False))
prows.append(paired_stats(j[j.analytic_panel], 'analytic_all|raw_positive_only_sensitivity', use_smooth=False))
tab_paired = pd.DataFrame(prows)
tab_paired.to_csv(os.path.join(HERE,'table_paired_fatal_vs_nonfatal.csv'), index=False, encoding='utf-8-sig')
print('--- paired fatal vs nonfatal'); print(tab_paired[['label','n_pairs','n_countries','median_fatal_ratio','median_nonfatal_ratio','median_ratio_of_ratios','geometric_mean_ratio_of_ratios','pct_fatal_gt_nonfatal','wilcoxon_p','spearman_rho','spearman_p']].round(4).to_string(index=False))

# ---- final dataset (full coded joint panel + main subset)
out = j.rename(columns={'ref_area.label':'country','time':'year','Male_f':'rate_fatal_male','Female_f':'rate_fatal_female','Total_f':'rate_fatal_total','Male_n':'rate_nonfatal_male','Female_n':'rate_nonfatal_female','Total_n':'rate_nonfatal_total','Male_nbF':'cases_fatal_male','Female_nbF':'cases_fatal_female','Total_nbF':'cases_fatal_total','Male_nbN':'cases_nonfatal_male','Female_nbN':'cases_nonfatal_female','Total_nbN':'cases_nonfatal_total','Total_wk':'workers_ref_total_thousands','Male_wk':'workers_ref_male_thousands','Female_wk':'workers_ref_female_thousands'}).copy()
out = out.sort_values(['country','year']).reset_index(drop=True)
# move key columns first
first = ['country','year','rate_fatal_male','rate_fatal_female','rate_fatal_total','rate_nonfatal_male','rate_nonfatal_female','rate_nonfatal_total','cases_fatal_male','cases_fatal_female','cases_fatal_total','cases_nonfatal_male','cases_nonfatal_female','cases_nonfatal_total','workers_ref_total_thousands','workers_ref_male_thousands','workers_ref_female_thousands','ratio_fatal_raw','ratio_fatal','ratio_method_fatal','ratio_nonfatal_raw','ratio_nonfatal','ratio_method_nonfatal','ratio_of_ratios','anomaly_rule','excluded_anomaly','analytic_panel','main_double_reported','sens_explicit_repcomp','sens_all_coverage','sens_double_compensated','sens_incl_EX4','work_denominator_unreliable']
first = [c for c in first if c in out.columns]; rest = [c for c in out.columns if c not in first]
out = out[first+rest]
out.to_csv(os.path.join(HERE,'analysis_dataset.csv'), index=False, encoding='utf-8-sig')
out[out.main_double_reported].to_csv(os.path.join(HERE,'analysis_main_panel.csv'), index=False, encoding='utf-8-sig')
print('written analysis_dataset.csv rows', len(out), 'cols', out.shape[1], '| analysis_main_panel.csv rows', int(out.main_double_reported.sum()))
# anomal rows table
j[j.excluded_anomaly].to_csv(os.path.join(HERE,'table_anomaly_rows.csv'), index=False, encoding='utf-8-sig')

# =====================================================================
# PART 4: counts JSON
# =====================================================================
def recs(df, cols): return json.loads(df[cols].to_json(orient='records', force_ascii=False))
def vc(s): return {str(k): int(v) for k,v in s.fillna('(missing)').value_counts().items()}
an_rows = j[j.excluded_anomaly].copy()
an_cols = ['ref_area.label','time','anomaly_rule','cov_code_fatal','cov_code_nonfatal','Male_f','Female_f','Total_f','Male_n','Female_n','Total_n','Male_nbF','Female_nbF','Total_nbF','Male_nbN','Female_nbN','Total_nbN','Male_wk','Female_wk','Total_wk','rec_fatal_Male','rec_fatal_Female','rec_fatal_Total','rec_nonfatal_Male','rec_nonfatal_Female','rec_nonfatal_Total','recon_ratio_fatal_Male','recon_ratio_fatal_Female','recon_ratio_fatal_Total','recon_ratio_nonfatal_Male','recon_ratio_nonfatal_Female','recon_ratio_nonfatal_Total','recon_status_fatal','recon_status_nonfatal','double_reported']
anomaly_records = recs(an_rows, an_cols)
# implied denominators for SA & Czechia/Slovakia for evidence
def implied(rate, cases):
    return float(cases/rate*100000) if pd.notna(rate) and rate>0 and pd.notna(cases) else None
sa = j[(j['ref_area.label']=='South Africa')&(j.time==2024)].iloc[0]
anomaly_extra = {
  'South_Africa_2024': {'implied_workers_from_published_fatal_rate_male': implied(sa.Male_f, sa.Male_nbF), 'implied_workers_from_published_fatal_rate_female': implied(sa.Female_f, sa.Female_nbF), 'implied_workers_from_published_fatal_rate_total': implied(sa.Total_f, sa.Total_nbF), 'workers_ref_thousands_total': float(sa.Total_wk), 'nonfatal_cases_total': float(sa.Total_nbN), 'nonfatal_cases_as_pct_of_workers_ref': float(100*sa.Total_nbN/(sa.Total_wk*1000)), 'recomputed_fatal_male': float(sa.rec_fatal_Male), 'recomputed_fatal_female': float(sa.rec_fatal_Female), 'recomputed_fatal_total': float(sa.rec_fatal_Total), 'published_fatal_male': float(sa.Male_f), 'published_fatal_female': float(sa.Female_f), 'published_fatal_total': float(sa.Total_f), 'published_nonfatal_male': float(sa.Male_n), 'published_nonfatal_female': float(sa.Female_n), 'published_nonfatal_total': float(sa.Total_n)},
  'Finland_2009_2010_neighbors_work_ref_total_thousands': {str(int(r.time)): float(r.Total_wk) for _,r in j[(j['ref_area.label']=='Finland') & (j.time.between(2005,2019))].iterrows()},
}
# raw WORK Finland neighbors incl non-joint years
wkfin = wk[(wk['ref_area.label']=='Finland') & (wk['classif1.label']==MIG) & (wk['sex.label']=='Total') & (wk.time.between(2000,2024))][['time','obs_value']]
anomaly_extra['Finland_work_ref_total_all_available_years_2000_2024'] = {str(int(r.time)): float(r.obs_value) for _,r in wkfin.iterrows()}
anomaly_extra['El_Salvador_series'] = recs(j[(j['ref_area.label']=='El Salvador')][['time','Male_f','Female_f','Total_f','Male_n','Female_n','Total_n','Total_nbF','Total_nbN','Total_wk','rec_fatal_Male','rec_fatal_Female','rec_nonfatal_Male','rec_nonfatal_Total','recon_status_fatal','recon_status_nonfatal','cov_code_fatal','cov_code_nonfatal']], ['time','Male_f','Female_f','Total_f','Male_n','Female_n','Total_n','Total_nbF','Total_nbN','Total_wk','rec_fatal_Male','rec_fatal_Female','rec_nonfatal_Male','rec_nonfatal_Total','recon_status_fatal','recon_status_nonfatal','cov_code_fatal','cov_code_nonfatal'])

def per_sex_recon(e):
    cn = 'nbF' if e=='fatal' else 'nbN'; rt = 'f' if e=='fatal' else 'n'; out = {}
    for sx in ['Male','Female','Total']:
        recv = j[f'{sx}_{cn}'] / j[f'{sx}_wk'] * 100; pub = j[f'{sx}_{rt}']
        comp = recv.notna() & pub.notna() & (pub>0)
        rel = (recv-pub).abs()/pub.abs()
        out[sx] = {'computable': int(comp.sum()), 'exact_abs_rel_le_0.5pct': int((comp & (rel<=0.005)).sum()), 'mismatch_gt_0.5pct': int((comp & (rel>0.005)).sum()), 'missing_nb': int(j[f'{sx}_{cn}'].isna().sum()), 'missing_work': int(j[f'{sx}_wk'].isna().sum()), 'pub_zero': int((pub==0).sum())}
    return out
recon_summary = {}
for e in ['fatal','nonfatal']:
    recon_summary[e] = {'status_both_sex': {str(k): int(v) for k,v in j[f'recon_status_{e}'].value_counts().items()}, 'by_sex': per_sex_recon(e), 'both_sex_exact': int((j[f'recon_status_{e}']=='exact').sum())}
work_flag_rows = recs(j[j.work_denominator_unreliable], ['ref_area.label','time','recon_status_fatal','recon_status_nonfatal','recon_ratio_fatal_Male','recon_ratio_fatal_Female','recon_ratio_fatal_Total','recon_ratio_nonfatal_Male','recon_ratio_nonfatal_Female','recon_ratio_nonfatal_Total','cov_code_fatal','cov_code_nonfatal','main_double_reported'])

zero_corrected = recs(j[(j.zero_pattern_fatal!='none') & (~j.both_zero_fatal)], ['ref_area.label','time','Male_f','Female_f','Male_nbF','Female_nbF','ratio_fatal_raw','ratio_fatal','ratio_method_fatal','cov_code_fatal','cov_code_nonfatal','main_double_reported'])
both_zero_rows = recs(j[j.both_zero_fatal | j.both_zero_nonfatal], ['ref_area.label','time','Male_f','Female_f','Male_n','Female_n','both_zero_fatal','both_zero_nonfatal','ratio_fatal','ratio_nonfatal'])

def period_counts(col):
    out = {}
    for lo,hi in [(1990,2025),(2000,2025),(2010,2025),(2015,2025),(2020,2025)]:
        d = j[j[col] & (j.time>=lo) & (j.time<=hi)]; out[f'{lo}-{hi}'] = cnt_tuple(d)
    return out
panel = {}
panel['base_joint'] = cnt_tuple(j)
panel['excluded_total'] = cnt_tuple(j[j.excluded_anomaly])
panel['excluded_by_rule'] = {str(k): cnt_tuple(j[j.anomaly_rule==k]) for k in j.loc[j.excluded_anomaly,'anomaly_rule'].unique()}
for key,col in [('analytic_panel','analytic_panel'),('main_double_reported','main_double_reported'),('sens_explicit_reported_or_compensated','sens_explicit_repcomp'),('sens_all_coverage','sens_all_coverage'),('double_compensated_only','sens_double_compensated'),('sens_incl_EX4','sens_incl_EX4')]:
    d = j[j[col]]; panel[key] = {**cnt_tuple(d), 'by_period': period_counts(col), 'countries_list': sorted(d['ref_area.label'].unique().tolist())}
panel['excluded_countries_entirely'] = sorted(set(j.loc[j.excluded_anomaly,'ref_area.label']) - set(j.loc[j.analytic_panel,'ref_area.label']))

coding = {
  'unit': 'country-year, Migrant status: Total, sex in {Male, Female}; source files RT (rates) for outcomes, NB (cases) and WORK (workers in reference group, thousands) for denominator reconciliation',
  'only_explicit_rule': '未在注释中明示的项一律编码为 Unspecified/unspecified，不依据来源、年份或他国惯例推断；仅把明示项改写为有限代码，原始字符串保留在 *_raw 列',
  'coverage_of_occupational_injuries': {'clause_source': 'note_indicator.label -> Coverage of occupational injuries', 'codes': {'Reported injuries': 'Reported', 'Compensated injuries': 'Compensated', 'Reported injuries, excluding ...': 'Other_explicit_reported_restricted', 'Reported injuries in construction projects only': 'Other_explicit_reported_restricted', 'Nonstandard coverage of occupational injuries': 'Other_explicit_nonstandard', 'missing clause': 'Unspecified'}},
  'type_of_rate_denominator': {'clause_source': 'note_indicator.label -> Type of rate', 'codes': {"Incidence rate (per 100'000 workers employed)": 'workers_employed', "Incidence rate (per 100'000 employees)": 'employees', "Incidence rate (per 100'000 persons insured)": 'insured_persons', "Incidence rate (per 100'000 full-time equivalents)": 'full_time_equivalents', "Incidence rate (per 100'000 workers exposed to risk)": 'workers_exposed_to_risk', 'missing clause': 'unspecified'}},
  'reference_group_coverage': {'clause_source': 'note_source.label -> Reference group coverage', 'codes': {'Employees': 'employees', 'Insured persons': 'insured_persons', 'Wage earners / blue collar / production workers': 'other_explicit (raw retained)', 'Nonstandard coverage of employed and/or unemployed persons': 'other_explicit (raw retained)', 'missing clause': 'unspecified'}},
  'derived_flags': {'double_reported': 'cov_code_fatal==Reported AND cov_code_nonfatal==Reported', 'both_explicit_rep_or_comp': 'cov_code_fatal in {Reported,Compensated} AND cov_code_nonfatal in {Reported,Compensated}', 'denom_same_explicit': 'denom codes both explicit (not unspecified) and equal', 'refgroup_same_explicit': 'reference group codes both explicit (not unspecified) and equal'},
}
def dist(df):
    return {'n_rows': int(len(df)), 'coverage_raw_fatal': vc(df['cov_raw_fatal']), 'coverage_raw_nonfatal': vc(df['cov_raw_nonfatal']), 'coverage_code_fatal': vc(df['cov_code_fatal']), 'coverage_code_nonfatal': vc(df['cov_code_nonfatal']), 'coverage_pair': vc(df['coverage_pair']), 'denom_raw_fatal': vc(df['denom_raw_fatal']), 'denom_raw_nonfatal': vc(df['denom_raw_nonfatal']), 'denom_code_fatal': vc(df['denom_code_fatal']), 'denom_code_nonfatal': vc(df['denom_code_nonfatal']), 'refgroup_raw_fatal': vc(df['refgroup_raw_fatal']), 'refgroup_raw_nonfatal': vc(df['refgroup_raw_nonfatal']), 'refgroup_code_fatal': vc(df['refgroup_code_fatal']), 'refgroup_code_nonfatal': vc(df['refgroup_code_nonfatal']), 'denom_same_explicit': int(df['denom_same_explicit'].sum()), 'denom_same_explicit_countries': int(df.loc[df['denom_same_explicit'],'ref_area.label'].nunique()), 'refgroup_same_explicit': int(df['refgroup_same_explicit'].sum()), 'refgroup_same_explicit_countries': int(df.loc[df['refgroup_same_explicit'],'ref_area.label'].nunique()), 'note_indicator_missing_fatal': int((~df['note_indicator_present_fatal']).sum()), 'note_indicator_missing_nonfatal': int((~df['note_indicator_present_nonfatal']).sum()), 'note_source_missing_fatal': int((~df['note_source_present_fatal']).sum()), 'note_source_missing_nonfatal': int((~df['note_source_present_nonfatal']).sum()), 'source_type_fatal': vc(df['source_code_fatal']), 'source_type_nonfatal': vc(df['source_code_nonfatal'])}
coding_dist = {'base_joint': dist(j), 'analytic_panel': dist(j[j.analytic_panel]), 'main_double_reported': dist(j[j.main_double_reported]), 'sens_explicit_reported_or_compensated': dist(j[j.sens_explicit_repcomp])}

counts = {
  'meta': {'task':'task-24 ILOSTAT 阶段2数据准备：计数分母核验、异常回查、口径编码与描述性性别比初表', 'generated_at':'2026-12-18 (Asia/Shanghai)', 'author_agent':'ilostat-stage2', 'workspace':'C:/Users/ThinkBook/Desktop/MyAIWork', 'write_scope':'论文流水线/阶段2-ILOSTAT', 'not_submitted': True},
  'sources': {'download_log': dl, 'files': file_meta, 'rt_rate_files_note': 'INJ_FATL_SEX_MIG_RT_A.csv 与 INJ_NFTL_SEX_MIG_RT_A.csv 为阶段1从 _src/cluster/paper-radar/_cache 读取的 round-002 下载件（2026-12-18 09:00–09:03）；本阶段未改动缓存，只重新计算 SHA256 并复核行数/国家数/TOC。', 'api_base':'https://rplumber.ilo.org/data/indicator/?id={ID}&type=label&format=.csv'},
  'base_joint': {**cnt_tuple(j), 'definition': 'RT 致死率与非致死率文件中，classif1=Migrant status: Total，同年同国 Male 与 Female 率值均非缺失。'}, 'sex_note_consistency': sex_note_check,
  'reconciliation': {'formula': 'recomputed_rate_per_100000 = NB_cases / (WORK_thousands * 1000) * 100000 = NB_cases / WORK_thousands * 100', 'exact_tolerance':'|recomputed/published - 1| <= 0.005 for both sexes', 'severe_threshold':'any non-missing sex ratio (recomputed/published) < 0.5 or > 2', 'by_outcome': recon_summary, 'work_denominator_unreliable_flag': {'definition':'not excluded as RT anomaly BUT recon_status_fatal or recon_status_nonfatal == severe_mismatch; published RT rates retained in analytic panel, but INJ_WORK counts for this country-year are not usable as denominator', 'n_rows': len(work_flag_rows), 'rows': work_flag_rows}},
  'anomaly_rules': [
    {'rule':'EX1','name':'Finland 2009–2010: RT rates reproducible from NB/WORK but WORK denominator ~1/100 of adjacent years; rates inflated ~100×','condition':'country=Finland AND year in {2009,2010}','evidence':'fatal male 28/10.291k=272.08; female 4/10.937k=36.57; nonfatal male 32313/10.291k=313992.81; WORK total 2009–2010=21.228/21.197 thousand vs 2005–2007=2097.6–2178.1 and 2019=2533.0 thousand; NB counts normal scale','action':'exclude country-year from all rate-based analyses; keep raw in analysis_dataset.csv with excluded_anomaly=TRUE'},
    {'rule':'EX2','name':'South Africa 2024: published fatal rates irreconcilable with NB counts & WORK denominator and reversed sex direction; nonfatal rates reproducible but counts exceed reference denominator','condition':'country=South Africa AND year=2024','evidence':'published fatal M116.076/F440.917/T556.992 vs recomputed from NB/WORK M1008.57/F266.59/T733.40; nonfatal exactly reproducible (M114197/F122936/T117869) but nonfatal cases=125841 > WORK total 106.763 thousand workers; see anomaly_extra','action':'exclude country-year from paired main panel; only joint year of South Africa so country drops'},
    {'rule':'EX3','name':'El Salvador 2009–2010: published RT rates ~1/100 of NB counts over WORK denominator for both fatal and nonfatal; WORK scale normal and 2000–2003 rates reconcile','condition':'country=El Salvador AND year in {2009,2010}','evidence':'2009 fatal published T0.15 vs recomputed T14.97; nonfatal published T30.09 vs recomputed ~3008.6; ratios ~92–102× for both sexes/outcomes; WORK total 681.45/695.75 thousand is same order as 2000–2003 571–581 thousand (no scale drop); fatal counts 102 (2009) / 96 (2010) deaths imply the published total fatal rate 0.15/0.14 per 100k would require ~68 million workers, implausible for El Salvador','action':'exclude country-year from all rate-based analyses'},
    {'rule':'EX4','name':'Czechia 2010 and Slovakia 2008: published fatal female rate irreconcilable with female NB count & WORK denominator while published Total equals recomputed Total and male/nonfatal reconcile; likely female-rate/count error','condition':'(Czechia 2010) OR (Slovakia 2008)','evidence':'Czechia 2010 published fatal female 9.867 vs recomputed 11/2076.836k=0.530 (ratio 0.054); Total published 2.807 = recomputed 121/4310.96k=2.807; Slovakia 2008 published fatal female 2.21 vs recomputed 2/935.705k=0.214 (ratio 0.097); Total published 4.20 = recomputed 80/1903.867k=4.202. Czechia 2010 is the only fatal M<F row in the analytic panel before exclusion.','action':'exclude both country-years from paired panel; nonfatal series alone remains usable for nonfatal-only analyses; sensitivity sens_incl_EX4 retains them'},
  ],
  'anomaly_rows': anomaly_records, 'anomaly_extra_evidence': anomaly_extra,
  'coding_schema': coding, 'coding_distributions': coding_dist,
  'panel': panel,
  'yearly_counts': recs(tab_cov_year, ['year','n_base_joint','n_excluded_anomaly','n_analytic_valid','n_countries_analytic','n_main_double_reported','n_countries_main','n_double_compensated','n_reported_or_compensated_both','n_unspecified_both','n_mixed','n_other_explicit','pct_main_double_reported']),
  'zero_handling': {'rule': '若同一 country-year 的官方率 Male>0 且 Female==0：使用 INJ_*_NB 案件数做 Haldane–Anscombe 校正 ratio=(cases_M+0.5)/(cases_F+0.5)。若 NB 对应性别的案件数缺失但官方率为 0，则该性别案件数按 0（零率蕴含零案件）；若阳性性别的 NB 案件数仍缺失则该行比值记 NaN。Male 与 Female 均>0 的行直接 ratio=rate_M/rate_F，不校正。', 'zero_correction_method': 'haldane_anscombe_counts', 'fatal_zero_patterns_base': {str(k): int(v) for k,v in j['zero_pattern_fatal'].value_counts().items()}, 'nonfatal_zero_patterns_base': {str(k): int(v) for k,v in j['zero_pattern_nonfatal'].value_counts().items()}, 'fatal_zero_patterns_analytic': {str(k): int(v) for k,v in j[j.analytic_panel]['zero_pattern_fatal'].value_counts().items()}, 'nonfatal_zero_patterns_analytic': {str(k): int(v) for k,v in j[j.analytic_panel]['zero_pattern_nonfatal'].value_counts().items()}, 'fatal_zero_patterns_main': {str(k): int(v) for k,v in j[j.main_double_reported]['zero_pattern_fatal'].value_counts().items()}, 'nonfatal_zero_patterns_main': {str(k): int(v) for k,v in j[j.main_double_reported]['zero_pattern_nonfatal'].value_counts().items()}, 'zero_corrected_rows_fatal': zero_corrected, 'both_zero_rows': both_zero_rows, 'note_both_zero': '两性官方率均为0时，Haldane–Anscombe 给出 ratio=1 但该行对性别比不提供信息；所有比值汇总均排除 both_zero 行（单列报告行数），不纳入分位数。', 'note_no_missing_ratio': '按上述规则，fatal 与 nonfatal 在全部692行均得到非缺失平滑比值（其中两性均0者标记为 both_zero 并在汇总中排除）。'},
  'descriptive_tables': {'overall': recs(tab_overall, list(tab_overall.columns)), 'by_coverage': recs(tab_cov, list(tab_cov.columns)), 'by_year': recs(tab_year, list(tab_year.columns)), 'paired_fatal_vs_nonfatal': recs(tab_paired, list(tab_paired.columns))},
  'definitions' : {'sex_ratio':'男/女；rate_M / rate_F（官方每10万工人率），零值按 zero_handling。ratio>1 表示男性率更高。', 'ratio_of_ratios':'ratio_fatal / ratio_nonfatal（同一 country-year）', 'median_iqr':'分位数基于 country-year 分布（未加权，不按人口/分母加权）', 'wilcoxon':'scipy.stats.wilcoxon on log(ratio_fatal)-log(ratio_nonfatal), two-sided; 描述性配对差异检验，不是因果推断' , 'spearman':'scipy.stats.spearmanr on smoothed ratios; raw-positive-only sensitivity excludes zero-corrected rows'},
  'limits_and_gaps': [
    'INJ_WORK_SEX_MIG_NB_A 并不是所有已发布 RT 率的严格分母：全样本 692 行中，男女两性均可在0.5%容差内复算的仅有 fatal 154 行、nonfatal 443 行；fatal 118 行缺 WORK、25 行缺 NB 计数、其余为不一致。因此主结局使用官方已发布率（RT），重算仅用于异常回查与分母可用性标记，不把重算率替换官方率。',
    '本阶段未另行下载就业/劳动力总量（如 EMP_TEMP_SEX_AGE_NB_A 或 World Bank 就业）作外部分母核验；仅使用 ILOSTAT 的 INJ_WORK_SEX_MIG_NB_A（121 国、4,867 行）。',
    'coverage/denominator/reference group 只编码备注明示项；note_indicator 在分析面板缺失 fatal 42/685、nonfatal 38/685；note_source 缺失 fatal 346、nonfatal 330；未明示项保持 Unspecified，不能解释为未定义或口径相同。',
    '分析面板仅 Migrant status: Total；Migrants/Non migrants 联合面板不足20国未纳入。',
    'ILOSTAT 数据随更新可能回溯修订；本轮下载/读取时间为 2026-12-18，哈希见 sources。',
    '描述性统计未加权、未控制国家构成变化；年份间中位数差异不能直接解释为时间趋势或政策效应。'
  ]
}
with open(os.path.join(HERE,'counts_stage2.json'), 'w', encoding='utf-8') as f: json.dump(counts, f, ensure_ascii=False, indent=1, default=lambda o: (None if (isinstance(o,float) and (np.isnan(o) or np.isinf(o))) else float(o) if isinstance(o,(np.floating,np.integer)) else str(o)))
print('written counts_stage2.json bytes', os.path.getsize(os.path.join(HERE,'counts_stage2.json')))