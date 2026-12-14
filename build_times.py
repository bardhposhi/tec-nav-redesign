# build_times.py - adds a key "k" to every pattern of lines.json and writes times/<route>.json (scheduled times)
# usage: python3 build_times.py gtfs.zip lines.json times
import sys, os, re, json, zipfile, hashlib
import numpy as np
import pandas as pd

ZIP, LINES, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
data = json.load(open(LINES, encoding='utf-8'))
z = zipfile.ZipFile(ZIP)

# 1) key of every pattern = hash(route | direction | stop ids)
pat = {}
for r in data['routes']:
    for p in r['patterns']:
        ids = [s[0] for s in p['stops']]
        p['k'] = hashlib.md5((r['id'] + '|' + str(p['dir']) + '|' + '|'.join(ids)).encode()).hexdigest()[:8]
        pat[(r['id'], p['dir'], tuple(ids))] = p['k']
route_ids = {r['id'] for r in data['routes']}

# 2) trips of those routes
trips = pd.read_csv(z.open('trips.txt'), dtype=str, usecols=['route_id', 'service_id', 'trip_id', 'direction_id'])
trips = trips[trips.route_id.isin(route_ids)]
tinfo = {t.trip_id: (t.route_id, int(t.direction_id), t.service_id) for t in trips.itertuples()}

# 3) stop times -> per trip arrays (stop code, seconds)
stops = pd.read_csv(z.open('stops.txt'), dtype=str, skipinitialspace=True)
sid_list = stops.stop_id.tolist()
code = {s: i for i, s in enumerate(sid_list)}

def secs(s):
    t = s.str.split(':', expand=True)
    return t[0].astype(float) * 3600 + t[1].astype(float) * 60 + t[2].astype(float)

acc = {}
use = ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence']
for ch in pd.read_csv(z.open('stop_times.txt'), usecols=use, dtype=str, chunksize=1500000):
    ch = ch[ch.trip_id.isin(tinfo.keys())]
    if ch.empty: continue
    arr = ch.arrival_time.where(ch.arrival_time.notna() & (ch.arrival_time.str.strip() != ''), ch.departure_time)
    ch = ch.assign(t=secs(arr.str.strip()), c=ch.stop_id.map(code), q=ch.stop_sequence.astype(int))
    for tid, g in ch.groupby('trip_id', sort=False):
        acc.setdefault(tid, []).append((g.q.values, g.c.values, g.t.values))

# 4) services used
svc_ids = sorted({v[2] for v in tinfo.values()})
cal = pd.read_csv(z.open('calendar.txt'), dtype=str).set_index('service_id')
try:
    cd = pd.read_csv(z.open('calendar_dates.txt'), dtype=str)
except Exception:
    cd = pd.DataFrame(columns=['service_id', 'date', 'exception_type'])
days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
svc = {}
for s in svc_ids:
    if s in cal.index:
        row = cal.loc[s]
        svc[s] = {'d': ''.join(str(row[d]).strip() for d in days), 'a': row['start_date'], 'b': row['end_date'], 'x': [], 'p': []}
    else:
        svc[s] = {'d': '0000000', 'a': '20000101', 'b': '20000101', 'x': [], 'p': []}
for r in cd.itertuples():
    if r.service_id in svc:
        svc[r.service_id]['x' if str(r.exception_type).strip() == '2' else 'p'].append(r.date)

# 5) group trips by route / pattern key
by_route = {}
for tid, parts in acc.items():
    route, d, sv = tinfo[tid]
    q = np.concatenate([p[0] for p in parts]); c = np.concatenate([p[1] for p in parts]); t = np.concatenate([p[2] for p in parts])
    o = np.argsort(q, kind='stable'); c, t = c[o], t[o]
    key = (route, d, tuple(sid_list[int(i)] for i in c))
    k = pat.get(key)
    if k is None or np.isnan(t).any():
        continue
    m = np.rint(t / 60).astype(int)
    by_route.setdefault(route, {}).setdefault(k, []).append((sv, m))

os.makedirs(OUT, exist_ok=True)
safe = lambda s: re.sub(r'[^A-Za-z0-9_.-]', '_', s)
total = 0
for route, pats in by_route.items():
    used = sorted({sv for lst in pats.values() for sv, _ in lst})
    idx = {s: i for i, s in enumerate(used)}
    out = {'v': 1, 'svcs': [svc[s] for s in used], 'pat': {}}
    for k, lst in pats.items():
        lst.sort(key=lambda x: int(x[1][0]))
        out['pat'][k] = [[idx[sv]] + [int(m[0])] + [int(x) for x in np.diff(m)] for sv, m in lst]
    with open(os.path.join(OUT, safe(route) + '.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, separators=(',', ':'))
    total += sum(len(v) for v in out['pat'].values())
with open(LINES, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
print('routes with times:', len(by_route), '| trips written:', total, '->', OUT)
