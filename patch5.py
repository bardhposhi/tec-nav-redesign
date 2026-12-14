# patch5.py - deviations (temporary detours) on a line: create, list, dates, applied to navigation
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
    ('>v6.1<', '>v6.2<'),
    ('<script src="ux2.js"></script>', '<script src="ux2.js"></script>\n<script src="ux3.js"></script>'),
])

UX3 = r'''// ux3.js - temporary deviations (detours) on the selected line
const DEVKEY = 'tec_dev';
let devs = [];
try { devs = JSON.parse(localStorage.getItem(DEVKEY) || '[]'); } catch (e) { devs = []; }
let curLine = null, curPattern = null, curApplied = [], curSkipped = 0, edit = null, devChanged = false;

function saveDevs() { try { localStorage.setItem(DEVKEY, JSON.stringify(devs)); } catch (e) {} }
function pad(n) { return String(n).padStart(2, '0'); }
function dayStr(add) { const d = new Date(); d.setDate(d.getDate() + (add || 0)); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
function frDate(s) { return s.split('-').reverse().join('/'); }
function r5(p) { return [Math.round(p[0] * 1e5) / 1e5, Math.round(p[1] * 1e5) / 1e5]; }
function devState(d) { const t = dayStr(0); if (d.off) return 'désactivée'; if (t < d.from) return 'à venir'; if (t > d.to) return 'expirée'; return 'active'; }

// ---------- applying the deviations to a pattern before navigation starts ----------
function applyDeviations(line, pattern) {
  curApplied = []; curSkipped = 0;
  const list = devs.filter(d => d.line === line.id && d.dir === pattern.dir && devState(d) === 'active');
  if (!list.length) return pattern;
  const base = buildRoute(pattern), cands = [];
  list.forEach(d => {
    const a = project(base, d.s[0], d.s[1], null), b = project(base, d.e[0], d.e[1], null);
    if (a && b && a.dist < 80 && b.dist < 80 && b.along > a.along + 15) cands.push({ d: d, a: a.along, b: b.along });
  });
  cands.sort((x, y) => x.a - y.a);
  const ok = []; let lastEnd = -1;
  cands.forEach(c => { if (c.a >= lastEnd) { ok.push(c); lastEnd = c.b; } });
  if (!ok.length) return pattern;
  const slice = (from, to) => {
    const out = [posAt(base, from)];
    for (let i = 0; i < base.pts.length; i++) if (base.cum[i] > from && base.cum[i] < to) out.push(base.pts[i]);
    out.push(posAt(base, to));
    return out;
  };
  let shape = [], cursor = 0;
  ok.forEach(c => { shape = shape.concat(slice(cursor, c.a), c.d.pts); cursor = c.b; });
  shape = shape.concat(slice(cursor, base.total));
  const stops = pattern.stops.filter((s, i) => {
    const al = base.stops[i].along;
    const hit = ok.some(c => al > c.a + 10 && al < c.b - 10);
    if (hit) curSkipped++;
    return !hit;
  });
  curApplied = ok.map(c => c.d);
  return Object.assign({}, pattern, { shape: shape, stops: stops });
}
function showDevNote() {
  let n = document.getElementById('devNote');
  if (!n) {
    n = document.createElement('div'); n.id = 'devNote'; n.style.cssText = 'font-size:13px;color:#ff9f0a;margin:0 0 6px';
    const st = document.getElementById('status'); st.parentNode.insertBefore(n, st);
  }
  n.textContent = curApplied.length ? '🚧 Déviation active jusqu’au ' + frDate(curApplied[0].to) + (curSkipped ? ' · ' + curSkipped + ' arrêt(s) supprimé(s)' : '') : '';
}
const _startNav3 = startNav;
startNav = function (line, pattern) {
  curLine = line; curPattern = pattern;
  _startNav3.call(this, line, applyDeviations(line, pattern));
  showDevNote();
};
const _stopAll3 = stopAll;
stopAll = function () { endEdit(); return _stopAll3.apply(this, arguments); };
const _rotMap3 = rotMap;
rotMap = function (d) { _rotMap3(window.__devEdit ? 0 : d); };

// ---------- creating a deviation ----------
function msg(t) { const m = document.getElementById('devMsg'); if (m) m.textContent = t; }
function startEdit() {
  if (!curLine || typeof map === 'undefined' || !map) { banner('Ouvrez d’abord une ligne (carte requise).'); return; }
  endEdit();
  edit = { step: 'start', base: buildRoute(curPattern), s: null, pts: [], e: null, layer: L.layerGroup().addTo(map), prevFollow: follow };
  window.__devEdit = true; follow = false; document.getElementById('bFollow').classList.remove('on'); rotMap(0);
  if (!map.__devClick) { map.on('click', onMapClick); map.__devClick = true; }
  drawBar(); redrawEdit();
}
function endEdit() {
  if (!edit) return;
  edit.layer.clearLayers(); edit.layer.remove();
  if (edit.prevFollow) { follow = true; document.getElementById('bFollow').classList.add('on'); }
  edit = null; window.__devEdit = false;
  rotMap(headUp ? -rot : 0);
  drawBar();
}
function onMapClick(e) {
  if (!edit || edit.step === 'form') return;
  const ll = [e.latlng.lat, e.latlng.lng];
  if (edit.step === 'start' || edit.step === 'end') {
    const pr = project(edit.base, ll[0], ll[1], null);
    if (pr.dist > 80) { msg('Trop loin de la ligne (' + Math.round(pr.dist) + ' m). Touchez plus près de la ligne bleue.'); return; }
    const snap = r5(posAt(edit.base, pr.along));
    if (edit.step === 'start') { edit.s = { along: pr.along, ll: snap }; edit.step = 'pts'; }
    else {
      if (pr.along < edit.s.along + 20) { msg('Le retour doit être après le début de la déviation (dans le sens de la ligne).'); return; }
      edit.e = { along: pr.along, ll: snap }; edit.step = 'form';
    }
  } else edit.pts.push(r5(ll));
  drawBar(); redrawEdit();
}
function redrawEdit() {
  if (!edit) return;
  edit.layer.clearLayers();
  const line = (edit.s ? [edit.s.ll] : []).concat(edit.pts, edit.e ? [edit.e.ll] : []);
  if (line.length > 1) L.polyline(line, { color: '#ff9f0a', weight: 5, dashArray: '8 8' }).addTo(edit.layer);
  edit.pts.forEach(p => L.circleMarker(p, { radius: 5, color: '#ff9f0a', weight: 2, fillColor: '#fff', fillOpacity: 1 }).addTo(edit.layer));
  if (edit.s) L.circleMarker(edit.s.ll, { radius: 10, color: '#fff', weight: 3, fillColor: '#ff9f0a', fillOpacity: 1 }).addTo(edit.layer);
  if (edit.e) L.circleMarker(edit.e.ll, { radius: 10, color: '#fff', weight: 3, fillColor: '#30d158', fillOpacity: 1 }).addTo(edit.layer);
}
function drawBar() {
  const b = document.getElementById('devBar');
  if (!edit) { b.style.display = 'none'; return; }
  const s = edit.step;
  const btn = (id, t) => '<button id="' + id + '" style="padding:11px 14px;margin:6px 6px 0 0;border-radius:10px;border:1px solid #2a2f3a;background:#1a1d24;color:#fff;font-size:14px">' + t + '</button>';
  const inp = 'background:#1a1d24;color:#fff;border:1px solid #2a2f3a;border-radius:8px;padding:6px';
  const title = s === 'start' ? '1/3 · Touchez la ligne bleue là où la déviation COMMENCE.'
    : s === 'pts' ? '2/3 · Touchez les points de la nouvelle route, dans l’ordre (' + edit.pts.length + ' point(s)).'
    : s === 'end' ? '3/3 · Touchez la ligne bleue là où vous REJOIGNEZ l’itinéraire.' : 'Dates de la déviation';
  let h = '<div style="font-size:16px;font-weight:600">' + title + '</div><div id="devMsg" style="margin:4px 0;color:#ff9f0a;font-size:13px"></div>';
  if (s === 'pts') h += btn('dvUndo', '↩ Annuler le dernier point') + btn('dvNext', 'Suite : point de retour →');
  if (s === 'end') h += btn('dvBack', '← Retour aux points');
  if (s === 'form') h += '<div>Du <input id="dvFrom" type="date" value="' + dayStr(0) + '" style="' + inp + '"> au <input id="dvTo" type="date" value="' + dayStr(7) + '" style="' + inp + '"></div>' +
    btn('dvAlign', '🛣 Aligner sur les routes') + btn('dvSave', '✔ Enregistrer');
  h += btn('dvCancel', '✕ Annuler');
  b.innerHTML = h; b.style.display = 'block';
  const on = (id, f) => { const el = document.getElementById(id); if (el) el.onclick = f; };
  on('dvCancel', endEdit);
  on('dvUndo', () => { edit.pts.pop(); drawBar(); redrawEdit(); });
  on('dvNext', () => { if (!edit.pts.length) { msg('Ajoutez au moins un point sur la nouvelle route.'); return; } edit.step = 'end'; drawBar(); redrawEdit(); });
  on('dvBack', () => { edit.step = 'pts'; edit.e = null; drawBar(); redrawEdit(); });
  on('dvAlign', alignRoads);
  on('dvSave', saveEdit);
}
function alignRoads() {
  const pts = [edit.s.ll].concat(edit.pts, [edit.e.ll]);
  if (pts.length > 25) { msg('Trop de points pour l’alignement automatique (max 23).'); return; }
  msg('Alignement en cours…');
  const coords = pts.map(p => p[1].toFixed(5) + ',' + p[0].toFixed(5)).join(';');
  fetch('https://router.project-osrm.org/route/v1/driving/' + coords + '?overview=full&geometries=geojson')
    .then(r => r.json())
    .then(j => {
      if (!j.routes || !j.routes[0]) throw new Error('aucun itinéraire');
      const g = j.routes[0].geometry.coordinates.map(c => r5([c[1], c[0]]));
      edit.pts = g.slice(1, -1); redrawEdit();
      msg('Aligné sur les routes (' + edit.pts.length + ' points). Vérifiez le tracé orange.');
    })
    .catch(err => msg('Alignement impossible : ' + err.message + ' (lignes droites conservées).'));
}
function saveEdit() {
  const from = document.getElementById('dvFrom').value, to = document.getElementById('dvTo').value;
  if (!from || !to || to < from) { msg('Dates invalides.'); return; }
  devs.push({ id: Date.now(), line: curLine.id, short: curLine.short, dir: curPattern.dir, s: edit.s.ll, e: edit.e.ll, pts: edit.pts, from: from, to: to });
  saveDevs(); endEdit(); startNav(curLine, curPattern);
}

// ---------- list of deviations ----------
function openDevList() {
  let ov = document.getElementById('devList');
  if (!ov) {
    ov = document.createElement('div'); ov.id = 'devList';
    ov.style.cssText = 'position:fixed;inset:0;z-index:99997;background:#0f1115;color:#fff;padding:16px;overflow:auto;font-family:system-ui,sans-serif';
    document.body.appendChild(ov);
  }
  renderDevList(); ov.style.display = 'block';
}
function renderDevList() {
  const ov = document.getElementById('devList');
  const inp = 'background:#1a1d24;color:#fff;border:1px solid #2a2f3a;border-radius:8px;padding:6px';
  const bs = 'padding:10px 14px;margin:6px 6px 0 0;border-radius:10px;border:1px solid #2a2f3a;background:#1a1d24;color:#fff;font-size:14px';
  let h = '<h1 style="font-size:22px;margin:0 0 12px">🚧 Déviations</h1>';
  if (!devs.length) h += '<div style="color:#9aa3b2">Aucune déviation enregistrée.</div>';
  devs.forEach((d, i) => {
    h += '<div style="background:#1a1d24;border-radius:12px;padding:12px;margin-bottom:10px"><div style="font-size:17px;font-weight:600">Ligne ' + d.short +
      ' <span style="font-size:13px;color:#ff9f0a">· ' + devState(d) + '</span></div>' +
      '<div style="margin:8px 0">Du <input type="date" data-i="' + i + '" data-k="from" value="' + d.from + '" style="' + inp + '"> au <input type="date" data-i="' + i + '" data-k="to" value="' + d.to + '" style="' + inp + '"></div>' +
      '<button data-t="off" data-i="' + i + '" style="' + bs + '">' + (d.off ? 'Activer' : 'Désactiver') + '</button><button data-t="del" data-i="' + i + '" style="' + bs + '">Supprimer</button></div>';
  });
  h += '<button id="devListClose" style="' + bs + '">Fermer</button>';
  ov.innerHTML = h;
  ov.querySelectorAll('input[type=date]').forEach(el => { el.onchange = () => { devs[+el.dataset.i][el.dataset.k] = el.value; saveDevs(); devChanged = true; renderDevList(); }; });
  ov.querySelectorAll('button[data-t]').forEach(el => {
    el.onclick = () => { const i = +el.dataset.i; if (el.dataset.t === 'del') devs.splice(i, 1); else devs[i].off = !devs[i].off; saveDevs(); devChanged = true; renderDevList(); };
  });
  document.getElementById('devListClose').onclick = () => {
    ov.style.display = 'none';
    if (devChanged && curLine) { devChanged = false; startNav(curLine, curPattern); }
  };
}

// ---------- UI wiring ----------
(function () {
  const first = document.querySelector('.btns'), row = document.createElement('div');
  row.className = 'btns'; row.style.marginTop = '8px';
  row.innerHTML = '<button id="bDev">🚧 Déviation</button><button id="bDevList">📋 Déviations</button>';
  first.parentNode.insertBefore(row, first.nextSibling);
  document.getElementById('bDev').onclick = startEdit;
  document.getElementById('bDevList').onclick = openDevList;
  const bar = document.createElement('div');
  bar.id = 'devBar';
  bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:99990;background:#0f1115;border-top:1px solid #2a2f3a;color:#fff;padding:12px 14px calc(12px + env(safe-area-inset-bottom));font-family:system-ui,sans-serif;display:none';
  document.body.appendChild(bar);
  const hb = window.handleBack;
  window.handleBack = function () {
    if (edit) { endEdit(); return true; }
    const ov = document.getElementById('devList');
    if (ov && ov.style.display === 'block') { document.getElementById('devListClose').click(); return true; }
    const so = document.getElementById('setOv');
    if (so && so.style.display === 'block') { so.style.display = 'none'; return true; }
    return hb ? hb() : false;
  };
})();
window.__ux3Loaded = true;
// END ux3.js
'''
(A / 'ux3.js').write_text(UX3, encoding='utf-8')
print('patch5 termine, motifs manquants :', missing)
