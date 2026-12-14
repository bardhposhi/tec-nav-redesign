# patch7.py - timetable: shows if you are on time, late or early compared with the scheduled times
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
    ('>v6.2<', '>v6.3<'),
    ('<script src="ux3.js"></script>', '<script src="ux3.js"></script>\n<script src="ux4.js"></script>'),
])

UX4 = r'''// ux4.js - timetable: on time / late / early
const TIMES_BASE = 'https://raw.githubusercontent.com/bardhposhi/tec-nav./main/times/';
let tt = { pattern: null, data: null, state: 'idle', trips: [], sel: null, manual: false, map: [] };

function ymd(d) { return d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }
function svcOn(s, D, wd) {
  if (s.x.indexOf(D) >= 0) return false;
  if (s.p.indexOf(D) >= 0) return true;
  return s.d.charAt(wd) === '1' && s.a <= D && D <= s.b;
}
function nowSecs() { const d = new Date(); return d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds(); }
function hhmm2(sec) { const m = (((Math.round(sec / 60)) % 1440) + 1440) % 1440; return pad(Math.floor(m / 60)) + ':' + pad(m % 60); }
function simOn() { return typeof simTimer !== 'undefined' && !!simTimer; }

function buildTrips() {
  const list = [], P = tt.data.pat[tt.pattern.k] || [], now = new Date(), yest = new Date(now.getTime() - 86400000);
  [[now, 0], [yest, -86400]].forEach(function (x) {
    const D = ymd(x[0]), wd = (x[0].getDay() + 6) % 7, shift = x[1];
    P.forEach(function (tr) {
      if (!svcOn(tt.data.svcs[tr[0]], D, wd)) return;
      let m = tr[1]; const t = [m * 60 + shift];
      for (let i = 2; i < tr.length; i++) { m += tr[i]; t.push(m * 60 + shift); }
      if (shift && t[t.length - 1] < -900) return;
      list.push({ t: t });
    });
  });
  list.sort(function (a, b) { return a.t[0] - b.t[0]; });
  return list;
}
function stopMap() {
  const orig = tt.pattern.stops, map = []; let j = 0;
  route.stops.forEach(function (rs) { while (j < orig.length && orig[j][0] !== rs.id) j++; map.push(j); j++; });
  return map;
}
function schedAt(trip, along) {
  const pts = [];
  route.stops.forEach(function (s, i) { const t = trip.t[tt.map[i]]; if (t != null) pts.push([s.along, t]); });
  if (!pts.length) return null;
  if (along <= pts[0][0]) return pts[0][1];
  for (let k = 1; k < pts.length; k++) {
    if (along <= pts[k][0]) {
      const a = pts[k - 1], b = pts[k], span = b[0] - a[0];
      return span > 0 ? a[1] + (b[1] - a[1]) * (along - a[0]) / span : b[1];
    }
  }
  return pts[pts.length - 1][1];
}
function ttRow() {
  let el = document.getElementById('ttRow');
  if (!el) {
    el = document.createElement('div'); el.id = 'ttRow';
    el.style.cssText = 'font-size:14px;margin:0 0 6px;color:#9aa3b2';
    el.onclick = openCourses;
    const st = document.getElementById('status'); st.parentNode.insertBefore(el, st);
  }
  return el;
}
function updateTT() {
  const el = ttRow();
  if (tt.state === 'loading') { el.textContent = '⏱ Horaires en chargement…'; return; }
  if (tt.state === 'none') { el.textContent = '⏱ Horaires indisponibles (mettez à jour les données dans GitHub).'; return; }
  if (tt.state !== 'ok' || !route) return;
  if (!tt.trips.length) { el.textContent = '⏱ Aucune course prévue en ce moment pour cette variante.'; return; }
  if (!nav || nav.along == null) { el.textContent = '⏱ ' + tt.trips.length + ' course(s) · touchez pour choisir.'; return; }
  const al = nav.along, sim = simOn();
  if (!tt.manual && (!tt.sel || !sim)) {
    const nowS = nowSecs(); let best = null, bd = 1e9, cd = 1e9;
    tt.trips.forEach(function (t) {
      const s = schedAt(t, sim ? 0 : al); if (s == null) return;
      const d = Math.abs(nowS - s);
      if (d < bd) { bd = d; best = t; }
      if (t === tt.sel) cd = d;
    });
    if (best && (!tt.sel || cd > bd + 180)) tt.sel = best;
  }
  if (!tt.sel) return;
  const s = schedAt(tt.sel, al); if (s == null) return;
  const dev = (sim ? s + 120 : nowSecs()) - s, m = Math.round(Math.abs(dev) / 60);
  let txt = 'À l’heure', col = '#30d158';
  if (Math.abs(dev) >= 60) { if (dev > 0) { txt = 'En retard de ' + m + ' min'; col = '#ff9f0a'; } else { txt = 'En avance de ' + m + ' min'; col = '#5ac8fa'; } }
  const si = route.stops.findIndex(function (x) { return x.along >= al - 20; });
  const nt = si >= 0 ? tt.sel.t[tt.map[si]] : null;
  el.innerHTML = '<span style="color:' + col + ';font-weight:700;font-size:16px">⏱ ' + txt + '</span><span style="color:#9aa3b2"> · course ' + hhmm2(tt.sel.t[0]) +
    (nt != null ? ' · prochain arrêt prévu ' + hhmm2(nt) : '') + (sim ? ' (simulation)' : '') + (tt.manual ? '' : ' · auto') + '</span>';
}
function openCourses() {
  if (tt.state !== 'ok' || !tt.trips.length) return;
  let ov = document.getElementById('ttList');
  if (!ov) {
    ov = document.createElement('div'); ov.id = 'ttList';
    ov.style.cssText = 'position:fixed;inset:0;z-index:99996;background:#0f1115;color:#fff;padding:16px;overflow:auto;font-family:system-ui,sans-serif';
    document.body.appendChild(ov);
  }
  const bs = 'display:block;width:100%;text-align:left;padding:13px;margin:0 0 8px;border-radius:10px;border:1px solid #2a2f3a;background:#1a1d24;color:#fff;font-size:16px';
  let h = '<h1 style="font-size:22px;margin:0 0 12px">⏱ Choisir la course</h1><button id="ttAuto" style="' + bs + '">Automatique' + (tt.manual ? '' : ' ✓') + '</button>';
  tt.trips.forEach(function (t, i) {
    h += '<button data-i="' + i + '" style="' + bs + (t === tt.sel && tt.manual ? ';border-color:#2d7ff9' : '') + '">' + hhmm2(t.t[0]) + ' → ' + hhmm2(t.t[t.t.length - 1]) + '</button>';
  });
  h += '<button id="ttClose" style="' + bs + '">Fermer</button>';
  ov.innerHTML = h; ov.style.display = 'block';
  document.getElementById('ttAuto').onclick = function () { tt.manual = false; ov.style.display = 'none'; updateTT(); };
  document.getElementById('ttClose').onclick = function () { ov.style.display = 'none'; };
  ov.querySelectorAll('button[data-i]').forEach(function (b) {
    b.onclick = function () { tt.sel = tt.trips[+b.dataset.i]; tt.manual = true; ov.style.display = 'none'; updateTT(); };
  });
}
function initTT(line, pattern) {
  tt = { pattern: pattern, data: null, state: 'loading', trips: [], sel: null, manual: false, map: [] };
  ttRow(); updateTT();
  if (!pattern.k) { tt.state = 'none'; updateTT(); return; }
  fetch(TIMES_BASE + String(line.id).replace(/[^A-Za-z0-9_.-]/g, '_') + '.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function (d) {
      if (tt.pattern !== pattern) return;
      tt.data = d; tt.map = stopMap(); tt.trips = buildTrips(); tt.state = 'ok'; updateTT();
    })
    .catch(function () { if (tt.pattern === pattern) { tt.state = 'none'; updateTT(); } });
}
const _startNav4 = startNav;
startNav = function (line, pattern) { _startNav4.apply(this, arguments); initTT(line, curPattern); };
const _onFix4 = onFix;
onFix = function () { _onFix4.apply(this, arguments); updateTT(); };
const _hb4 = window.handleBack;
window.handleBack = function () {
  const ov = document.getElementById('ttList');
  if (ov && ov.style.display === 'block') { ov.style.display = 'none'; return true; }
  return _hb4 ? _hb4() : false;
};
window.__ux4Loaded = true;
// END ux4.js
'''
(A / 'ux4.js').write_text(UX4, encoding='utf-8')
print('patch7 termine, motifs manquants :', missing)
