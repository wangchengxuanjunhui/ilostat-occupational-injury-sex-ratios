# -*- coding: utf-8 -*-
# task-24 / ilostat-stage2: 从 ILOSTAT R API 公开端点下载计数与分母指标原始 CSV，记录 URL/时间/字节/SHA256。
import os, sys, time, json, hashlib, urllib.request, datetime
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raw')
os.makedirs(OUT, exist_ok=True)
IDS = ['INJ_FATL_SEX_MIG_NB_A', 'INJ_NFTL_SEX_MIG_NB_A', 'INJ_WORK_SEX_MIG_NB_A']
BASE = 'https://rplumber.ilo.org/data/indicator/?id={id}&type=label&format=.csv'
log = []
for iid in IDS:
    url = BASE.format(id=iid)
    dst = os.path.join(OUT, iid + '.csv')
    t0 = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='seconds')
    rec = {'id': iid, 'url': url, 'started': t0}
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (research data fetch; task-24)'})
        with urllib.request.urlopen(req, timeout=90) as r:
            rec['http_status'] = r.status
            rec['content_type'] = r.headers.get('Content-Type')
            data = r.read()
        with open(dst, 'wb') as f: f.write(data)
        rec['bytes'] = len(data)
        rec['sha256'] = hashlib.sha256(data).hexdigest()
        rec['saved_to'] = dst
        rec['ok'] = True
    except Exception as e:
        rec['ok'] = False; rec['error'] = repr(e)
    rec['finished'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='seconds')
    log.append(rec)
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    time.sleep(1)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'download_log.json'), 'w', encoding='utf-8') as f:
    json.dump(log, f, ensure_ascii=False, indent=1)
