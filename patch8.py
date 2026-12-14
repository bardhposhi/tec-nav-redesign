# patch8.py - lighter live data (protobuf probing, refresh levels, gzip), off-route clean-ups
import pathlib
missing = 0

def edit(path, pairs):
    global missing
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new)
        else:
            missing += 1
            print('!! NON TROUVE dans', path, ':', old[:70])
    p.write_text(s, encoding='utf-8')

A = 'app/src/main/assets/'

edit('app/src/main/java/com/bardh/tecnav/MainActivity.java', [
    ('c.setRequestProperty("Accept", "application/x-protobuf, application/json, */*");',
     'c.setRequestProperty("Accept", "application/x-protobuf, application/json, */*");\n            c.setRequestProperty("Accept-Encoding", "gzip");'),
    ('if (in == null) in = new ByteArrayInputStream(new byte[0]);',
     'if (in == null) in = new ByteArrayInputStream(new byte[0]);\n'
     '            headers.put("X-Net-Bytes", String.valueOf(c.getContentLength()));\n'
     '            if ("gzip".equalsIgnoreCase(c.getContentEncoding())) {\n'
     '                try { in = new java.util.zip.GZIPInputStream(in); } catch (Exception e) { in = new ByteArrayInputStream(new byte[0]); }\n'
     '            }'),
])

edit(A + 'index.html', [
    ('>v6.3<', '>v6.4<'),
    ('<script src="ux4.js"></script>', '<script src="ux4.js"></script>\n<script src="ux5.js"></script>'),
])

edit(A + 'rt.js', [
    ('timer = setInterval(refresh, 20000);', 'timer = setInterval(refresh, 5000);'),
    ('if (busy || !live || !ctx || !apiKey) { render(); return; }',
     'if (busy || !live || !ctx || !apiKey || Date.now() - (window.__lastVp || 0) < DL.vp - 500) { render(); return; }'),
    ('busy = true;', 'busy = true; window.__lastVp = Date.now();'),
    ('if (Date.now() - (window.__lastTu || 0) > 110000) {', 'if (DL.tu > 0 && Date.now() - (window.__lastTu || 0) > DL.tu) {'),
    ('window.__lastTu = 0; sizes', 'window.__lastTu = 0; window.__lastVp = 0; sizes'),
    ("' · ' + sizes.vp + ' Ko'", "' · ' + FMT.name + ' ' + sizes.vp + ' Ko' + FMT.wire('vp')"),
    ("' Ko (' + trips.length + ' trajets)'", "' Ko (' + trips.length + ' trajets)' + FMT.wire('tu')"),
    ('const along = nav && nav.along != null ? nav.along : 0;',
     "if (nav && nav.offCount >= 3) { b.textContent = ''; return; }\n    const along = nav && nav.along != null ? nav.along : 0;"),
    ("const r = await fetch(url, { headers: { 'X-Api-Key': apiKey }, cache: 'no-store' });",
     "await FMT.ready(apiKey);\n    const r = await fetch(url + FMT.q, { headers: { 'X-Api-Key': apiKey }, cache: 'no-store' });"),
    ('const ab = await r.arrayBuffer();',
     "const ab = await r.arrayBuffer();\n    FMT.wires[url.indexOf('vehicle') >= 0 ? 'vp' : 'tu'] = +(r.headers.get('X-Net-Bytes') || 0);"),
    ("'⏱ Horaires en direct en attente…'",
     "(DL.tu === 0 ? '⏱ Horaires en direct désactivés (mode économie).' : '⏱ Horaires en direct en attente…')"),
])

edit(A + 'app.js', [
    ("'à ' + fmtDist(st.dist) + ' de l’itinéraire';",
     "'à ' + fmtDist(st.dist) + ' de l’itinéraire'; $('stopTxt').textContent = '—'; $('stopSub').textContent = '';"),
])

edit(A + 'ux4.js', [
    ('if (!nav || nav.along == null) {',
     "if (nav && nav.offCount >= 3) { el.textContent = '⏱ Hors itinéraire : horaire non calculé.'; return; }\n  if (!nav || nav.along == null) {"),
])

edit(A + 'ux2.js', [
    ("""'<div style="color:#9aa3b2;margin-top:22px">Données des lignes</div><div id="setData" style="margin-top:4px"></div>' +""",
     """'<div style="color:#9aa3b2;margin-top:22px">Données en direct (internet mobile)</div>' +
    '<button id="dlEco" style="' + bs + '">Économie</button><button id="dlNormal" style="' + bs + '">Normal</button><button id="dlFull" style="' + bs + '">Complet</button>' +
    '<div id="dlInfo" style="color:#9aa3b2;font-size:13px;margin-top:6px"></div>' +
    '<div style="color:#9aa3b2;margin-top:22px">Données des lignes</div><div id="setData" style="margin-top:4px"></div>' +"""),
])

UX5 = r'''// ux5.js - lighter live data: protobuf probing, refresh levels
const DL_LEVELS = {
  eco: { vp: 60000, tu: 0, txt: 'Positions toutes les 60 s, sans horaires en direct.' },
  normal: { vp: 30000, tu: 300000, txt: 'Positions toutes les 30 s, horaires en direct toutes les 5 min.' },
  full: { vp: 20000, tu: 110000, txt: 'Positions toutes les 20 s, horaires toutes les 110 s (beaucoup de données).' }
};
let dlName = 'normal';
try { dlName = localStorage.getItem('tec_data') || 'normal'; } catch (e) {}
let DL = DL_LEVELS[dlName] || DL_LEVELS.normal;

const FMT = {
  q: '', name: 'json', done: false, p: null, wires: { vp: 0, tu: 0 },
  load: function () {
    try { const v = JSON.parse(localStorage.getItem('tec_fmt') || 'null'); if (v) { this.q = v.q; this.name = v.name; this.done = true; } } catch (e) {}
  },
  finish: function (q, name) {
    this.q = q; this.name = name; this.done = true;
    try { localStorage.setItem('tec_fmt', JSON.stringify({ q: q, name: name })); } catch (e) {}
  },
  wire: function (kind) {
    const w = this.wires[kind];
    return w > 0 ? ' [réseau ' + Math.max(1, Math.round(w / 1024)) + ' Ko]' : '';
  },
  ready: function (key) {
    if (this.done) return Promise.resolve();
    if (!this.p) { const self = this; this.p = this.probe(key).then(function () { self.p = null; }, function () { self.p = null; }); }
    return this.p;
  },
  // asks the position feed for a protobuf version (much smaller than JSON); the answer is remembered
  probe: function (key) {
    const self = this, cands = ['protobuf', 'pb', 'proto'], url = '/proxy/api/gtfs/feed/tec/rt/vehicle-position/';
    let i = 0, bad = false;
    function next() {
      if (i >= cands.length) { if (!bad) self.finish('', 'json'); return Promise.resolve(); }
      const c = cands[i++];
      return fetch(url + '?format=' + c, { headers: { 'X-Api-Key': key }, cache: 'no-store' })
        .then(function (r) {
          if (r.status === 401 || r.status === 403) { bad = true; i = cands.length; return next(); }
          if (!r.ok) return next();
          return r.arrayBuffer().then(function (ab) {
            const b = new Uint8Array(ab);
            if (b.length && b[0] !== 0x7b) {
              try { window.__decodeFeed(ab); self.finish('?format=' + c, c); return; } catch (e) {}
            }
            return next();
          });
        })
        .catch(function () { bad = true; return next(); });
    }
    return next();
  }
};
FMT.load();

function setDL(name) {
  dlName = name; DL = DL_LEVELS[name];
  try { localStorage.setItem('tec_data', name); } catch (e) {}
  [['dlEco', 'eco'], ['dlNormal', 'normal'], ['dlFull', 'full']].forEach(function (x) {
    const b = document.getElementById(x[0]); if (b) b.classList.toggle('on', x[1] === name);
  });
  const i = document.getElementById('dlInfo'); if (i) i.textContent = DL.txt;
}
(function () {
  const w = { dlEco: 'eco', dlNormal: 'normal', dlFull: 'full' };
  Object.keys(w).forEach(function (id) { const b = document.getElementById(id); if (b) b.onclick = function () { setDL(w[id]); }; });
  setDL(dlName);
})();
window.__ux5Loaded = true;
// END ux5.js
'''
pathlib.Path(A + 'ux5.js').write_text(UX5, encoding='utf-8')
print('patch8 termine, motifs manquants :', missing)
