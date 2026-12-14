# build_lines.py - turns a LETEC GTFS zip into the compact lines.json used by the app
# usage: python3 build_lines.py gtfs.zip lines.json
import sys, json, math, zipfile, datetime
import numpy as np
import pandas as pd

SRC, OUT = sys.argv[1], sys.argv[2]
MIN_SHARE, MAX_VARIANTS = 0.05, 6          # keep variants used by >=5% of trips, max 6 per direction
z = zipfile.ZipFile(SRC)

routes = pd.read_csv(z.open('routes.txt'), dtype=str, skipinitialspace=True)
trips = pd.read_csv(z.open('trips.txt'), dtype=str, usecols=['route_id', 'direction_id', 'trip_id', 'shape_id']).dropna(subset=['shape_id'])
cnt = trips.groupby(['route_id', 'direction_id', 'shape_id']).size().reset_index(name='n')
rep = trips.drop_duplicates(['route_id', 'direction_id', 'shape_id'])
cnt = cnt.merge(rep, on=['route_id', 'direction_id', 'shape_id'])
tot = cnt.groupby(['route_id', 'direction_id'])['n'].transform('sum')
cnt['share'] = cnt['n'] / tot
cnt = cnt.sort_values(['route_id', 'direction_id', 'n'], ascending=[True, True, False])
cnt['rank'] = cnt.groupby(['route_id', 'direction_id']).cumcount()
cand = cnt[(cnt['rank'] == 0) | (cnt['share'] >= MIN_SHARE)]
cand = cand[cand['rank'] < MAX_VARIANTS * 3]       # cheap upper bound before de-duplication

shape_ids, trip_ids = set(cand.shape_id), set(cand.trip_id)
parts = []
for ch in pd.read_csv(z.open('shapes.txt'), usecols=['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence'], dtype={'shape_id': str}, chunksize=2000000):
    parts.append(ch[ch.shape_id.isin(shape_ids)])
shapes = pd.concat(parts).sort_values(['shape_id', 'shape_pt_sequence'])
parts = []
for ch in pd.read_csv(z.open('stop_times.txt'), usecols=['trip_id', 'stop_id', 'stop_sequence'], dtype={'trip_id': str, 'stop_id': str}, chunksize=2000000):
    parts.append(ch[ch.trip_id.isin(trip_ids)])
st = pd.concat(parts).sort_values(['trip_id', 'stop_sequence'])
stops = pd.read_csv(z.open('stops.txt'), dtype=str, skipinitialspace=True)
stops['stop_lat'] = stops.stop_lat.astype(float); stops['stop_lon'] = stops.stop_lon.astype(float)
sdict = {r.stop_id: (r.stop_name, r.stop_lat, r.stop_lon) for r in stops.itertuples()}

def rdp(pts, eps):
    n = len(pts)
    if n < 3: return list(range(n))
    keep = np.zeros(n, bool); keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1: continue
        p, q = pts[a], pts[b]; seg = pts[a + 1:b]; d = q - p; L = math.hypot(*d)
        dist = np.hypot(*(seg - p).T) if L == 0 else np.abs(d[0] * (seg[:, 1] - p[1]) - d[1] * (seg[:, 0] - p[0])) / L
        i = int(np.argmax(dist))
        if dist[i] > eps:
            m = a + 1 + i; keep[m] = True; stack.append((a, m)); stack.append((m, b))
    return list(np.nonzero(keep)[0])

shape_s = {}
for sid, g in shapes.groupby('shape_id'):
    lat, lon = g.shape_pt_lat.values, g.shape_pt_lon.values
    k = math.cos(math.radians(lat.mean()))
    pts = np.column_stack([lon * 111320 * k, lat * 110540])
    shape_s[sid] = [[round(float(lat[i]), 5), round(float(lon[i]), 5)] for i in rdp(pts, 5.0)]
stops_by_trip = {t: g.stop_id.tolist() for t, g in st.groupby('trip_id')}

out = {r.route_id: {'id': r.route_id, 'agency': r.agency_id, 'short': r.route_short_name, 'long': r.route_long_name, 'patterns': []} for r in routes.itertuples()}
seen = set()
for c in cand.itertuples():                 # already ordered by trips, most used first
    key = (c.route_id, c.direction_id, tuple(stops_by_trip.get(c.trip_id, [])))
    if key in seen or c.shape_id not in shape_s: continue
    r = out.get(c.route_id)
    if r is None or sum(1 for p in r['patterns'] if p['dir'] == int(c.direction_id)) >= MAX_VARIANTS: continue
    sl = [[sid, *sdict[sid][:1], round(sdict[sid][1], 5), round(sdict[sid][2], 5)] for sid in stops_by_trip.get(c.trip_id, []) if sid in sdict]
    if not sl: continue
    seen.add(key)
    r['patterns'].append({'dir': int(c.direction_id), 'n': int(c.n), 'shape': shape_s[c.shape_id], 'stops': sl})
for r in out.values():
    r['patterns'].sort(key=lambda p: (p['dir'], -p['n']))

start = ''
try:
    fi = pd.read_csv(z.open('feed_info.txt'), dtype=str)
    start = fi.iloc[0].get('feed_start_date', '')
    start = start[:4] + '-' + start[4:6] + '-' + start[6:8] if start and len(start) == 8 else start
except Exception:
    pass
data = {'source': 'LETEC GTFS, horaire du ' + start if start else 'LETEC GTFS',
        'generated': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'),
        'routes': [v for v in out.values() if v['patterns']]}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
print('routes', len(data['routes']), 'patterns', sum(len(r['patterns']) for r in data['routes']), '->', OUT)
