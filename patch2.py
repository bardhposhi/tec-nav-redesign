# patch2.py - JSON live feed, map oriented to heading (like Google Maps), settings, remote data updates
import pathlib
A = pathlib.Path('app/src/main/assets')
missing = 0

def edit(name, pairs):
    global missing
    p = A / name
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new)
        else:
            missing += 1
            print('!! NON TROUVE dans', name, ':', old[:70])
    p.write_text(s, encoding='utf-8')

edit('index.html', [
    ('>v5<', '>v6<'),
    ('<div id="map"></div>', '<div id="mapwrap"><div id="map"></div></div>'),
    ('<script src="ux.js"></script>', '<script src="ux.js"></script>\n<script src="ux2.js"></script>'),
])

REMOTE_JS = r'''const REMOTE_LINES = 'https://raw.githubusercontent.com/bardhposhi/tec-nav./main/lines.json';
function fetchLines(signal) {
  const c = new AbortController(), t = setTimeout(() => c.abort(), 15000);
  return fetch(REMOTE_LINES, { cache: 'no-cache', signal: c.signal })
    .then(r => { clearTimeout(t); if (!r.ok) throw new Error('HTTP ' + r.status); window.__dataFrom = 'GitHub'; return r; })
    .catch(() => { clearTimeout(t); window.__dataFrom = 'données intégrées'; return fetch('lines.json', { signal: signal }); });
}
function showDataInfo(d) {
  window.__dataInfo = (d.source || 'données') + (d.generated ? ' (mise à jour ' + d.generated + ')' : '') + ' · ' + (window.__dataFrom || '');
  const n = document.querySelector('#s-list .note');
  if (n) n.textContent += ' ' + window.__dataInfo + '.';
}
function loadData() {'''

edit('app.js', [
    ('function loadData() {', REMOTE_JS),
    ('function ensureMap() {', 'function ensureMap() { layoutMap();'),
    ("fetch('lines.json', { signal: ctl.signal })", 'fetchLines(ctl.signal)'),
    ('-1 : 1));\n      renderChips(); renderList();', '-1 : 1));\n      renderChips(); renderList(); showDataInfo(d);'),
])

edit('rt.js', [
    ("if (buf[0] === 0x7b) throw new Error('la réponse est du JSON, pas du protobuf : ' + dec.decode(buf.subarray(0, 80)));",
     "if (buf[0] === 0x7b) return decodeJsonFeed(dec.decode(buf));"),
    ('v.trip.route === id', 'sameRoute(v.trip.route, id)'),
    ('tr.route !== ctx.line.id', '!sameRoute(tr.route, ctx.line.id)'),
    ("' bus sur la ligne'", "' bus sur la ligne (sur ' + vehicles.length + ')'"),
    ("' KB'", "' Ko'"),
    ("(sizes.tu ? ' + ' + sizes.tu + ' Ko' : '')", "(sizes.tu ? ' + ' + sizes.tu + ' Ko (' + trips.length + ' trajets)' : '')"),
])

UX2 = r'''// ux2.js - JSON feed, map oriented to heading, settings, remote data
// ---------- GTFS-RT as JSON ----------
function jn(x) {
  if (x == null) return undefined;
  if (typeof x === 'number') return x;
  if (typeof x === 'string') { const v = Number(x); return isNaN(v) ? undefined : v; }
  if (typeof x === 'object' && 'low' in x) return (x.high | 0) * 4294967296 + (x.low >>> 0);
  return undefined;
}
function jg(o, a, b) { return o == null ? undefined : (o[a] !== undefined ? o[a] : o[b]); }
function sameRoute(a, b) {
  if (!a || !b) return false;
  return a === b || String(a).split('-')[0] === String(b).split('-')[0];
}
function decodeJsonFeed(text) {
  const f = JSON.parse(text), out = { veh: [], tu: [] };
  const trip = t => t ? { id: jg(t, 'tripId', 'trip_id'), route: jg(t, 'routeId', 'route_id'), dir: jn(jg(t, 'directionId', 'direction_id')) } : undefined;
  (f.entity || f.entities || []).forEach(e => {
    const v = e.vehicle || e.vehiclePosition || e.vehicle_position;
    if (v && v.position) {
      const d = v.vehicle || {};
      out.veh.push({ lat: jn(v.position.latitude) || 0, lon: jn(v.position.longitude) || 0, speed: jn(v.position.speed),
        ts: jn(v.timestamp), trip: trip(v.trip), id: d.id, label: d.label });
    }
    const t = e.tripUpdate || e.trip_update;
    if (t) {
      const stus = (jg(t, 'stopTimeUpdate', 'stop_time_update') || []).map(s => {
        const a = s.arrival && jn(s.arrival.time) ? s.arrival : (s.departure || s.arrival || {});
        return { id: jg(s, 'stopId', 'stop_id'), t: jn(a.time), d: jn(a.delay) };
      });
      out.tu.push({ trip: trip(t.trip), stus: stus });
    }
  });
  // protobuf-JSON omits zero values: a missing direction means 0 when other trips carry a direction
  const all = out.veh.map(v => v.trip).concat(out.tu.map(t => t.trip)).filter(Boolean);
  if (all.some(t => t.dir != null)) all.forEach(t => { if (t.dir == null) t.dir = 0; });
  return out;
}

// ---------- map oriented to the direction of travel ----------
let headUp = true;
try { headUp = localStorage.getItem('tec_orient') !== 'north'; } catch (e) {}
const css = document.createElement('style');
css.textContent = '#mapwrap{flex:1;min-height:0;position:relative;overflow:hidden;background:#222}' +
  '#mapwrap #map{flex:none;position:absolute;transition:transform .35s linear;transform-origin:50% 50%}' +
  '#s-list header{position:relative} .gear{background:none;border:0;color:#9aa3b2;font-size:26px;padding:4px 8px}';
document.head.appendChild(css);
function layoutMap() {
  const wrap = document.getElementById('mapwrap'), m = document.getElementById('map');
  if (!wrap || !m) return;
  const w = wrap.clientWidth, h = wrap.clientHeight;
  if (!w || !h) return;
  const cx = w / 2, cy = h * 0.62;                        // the position stays in the lower part of the screen
  const R = Math.ceil(Math.hypot(Math.max(cx, w - cx), Math.max(cy, h - cy)));
  m.style.width = (2 * R) + 'px'; m.style.height = (2 * R) + 'px';
  m.style.left = (cx - R) + 'px'; m.style.top = (cy - R) + 'px';
  if (typeof map !== 'undefined' && map) map.invalidateSize();
}
function rotMap(deg) {
  const m = document.getElementById('map');
  if (m) m.style.transform = 'rotate(' + Math.round(deg) + 'deg)';
}
if (window.ResizeObserver) new ResizeObserver(layoutMap).observe(document.getElementById('mapwrap'));
const _setHeading = setHeading;
setHeading = function (lat, lon) { _setHeading(lat, lon); rotMap(headUp ? -rot : 0); };
const _startNav2 = startNav;
startNav = function () { _startNav2.apply(this, arguments); layoutMap(); rotMap(0); };

// ---------- settings ----------
function setOrient(up) {
  headUp = up;
  try { localStorage.setItem('tec_orient', up ? 'head' : 'north'); } catch (e) {}
  document.getElementById('oriHead').classList.toggle('on', up);
  document.getElementById('oriNorth').classList.toggle('on', !up);
  rotMap(up ? -rot : 0);
}
function openSettings() {
  document.getElementById('setKeyState').textContent = document.getElementById('rtKeyState').textContent;
  document.getElementById('setData').textContent = window.__dataInfo || 'pas encore chargées';
  document.getElementById('setOv').style.display = 'block';
}
(function () {
  const ov = document.createElement('div');
  ov.id = 'setOv';
  ov.style.cssText = 'position:fixed;inset:0;z-index:99998;background:#0f1115;color:#fff;padding:18px;overflow:auto;display:none;font-family:system-ui,sans-serif';
  const bs = 'padding:12px;border-radius:10px;border:1px solid #2a2f3a;background:#1a1d24;color:#fff;font-size:15px;margin:6px 6px 0 0';
  ov.innerHTML = '<h1 style="font-size:22px;margin:0 0 14px">⚙ Paramètres</h1>' +
    '<div style="color:#9aa3b2">Clé API (temps réel)</div>' +
    '<input id="setKey" type="text" autocomplete="off" placeholder="Collez la clé ici" style="width:100%;padding:11px;border-radius:10px;border:1px solid #2a2f3a;background:#1a1d24;color:#fff;font-size:15px;margin-top:6px">' +
    '<button id="setKeySave" style="' + bs + '">Enregistrer</button> <span id="setKeyState" style="color:#9aa3b2"></span>' +
    '<div style="color:#9aa3b2;margin-top:22px">Orientation de la carte</div>' +
    '<button id="oriHead" style="' + bs + '">Cap en haut</button><button id="oriNorth" style="' + bs + '">Nord en haut</button>' +
    '<div style="color:#9aa3b2;margin-top:22px">Données des lignes</div><div id="setData" style="margin-top:4px"></div>' +
    '<button id="setClose" style="' + bs + ';margin-top:26px">Fermer</button>';
  document.body.appendChild(ov);
  const st = document.createElement('style');
  st.textContent = '#setOv button.on{background:#2d7ff9;border-color:#2d7ff9}';
  document.head.appendChild(st);
  document.getElementById('setClose').onclick = function () { ov.style.display = 'none'; };
  document.getElementById('setKeySave').onclick = function () {
    document.getElementById('rtKeyIn').value = document.getElementById('setKey').value;
    document.getElementById('rtKeySave').click();
    document.getElementById('setKey').value = '';
    document.getElementById('setKeyState').textContent = document.getElementById('rtKeyState').textContent;
  };
  document.getElementById('oriHead').onclick = function () { setOrient(true); };
  document.getElementById('oriNorth').onclick = function () { setOrient(false); };
  setOrient(headUp);
  const g1 = document.createElement('button');
  g1.className = 'gear'; g1.textContent = '⚙'; g1.style.cssText = 'position:absolute;right:10px;top:10px';
  g1.onclick = openSettings;
  document.querySelector('#s-list header').appendChild(g1);
  const g2 = document.createElement('button');
  g2.className = 'back'; g2.textContent = '⚙'; g2.style.cssText = 'margin-left:auto;font-size:24px';
  g2.onclick = openSettings;
  document.getElementById('top').appendChild(g2);
})();
window.__ux2Loaded = true;
// END ux2.js
'''
(A / 'ux2.js').write_text(UX2, encoding='utf-8')
print('patch2 termine, motifs manquants :', missing)
