# patch3.py - region filter fix (the new feed has one agency "tec"), cleaner data date, settings button highlight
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

FIX_JS = r'''function fixAgency(r) {
  if (AGENCIES[r.agency]) return;
  const m = /(?:^|[^A-Za-z])([BCHLN])\d{2,}/.exec(String(r.id || ''));
  if (m) r.agency = m[1];
}
function showDataInfo(d) {'''

edit('app.js', [
    ('function showDataInfo(d) {', FIX_JS),
    ('DATA = d.routes.slice().sort(', 'd.routes.forEach(fixAgency); DATA = d.routes.slice().sort('),
    ("const all = [['', 'Toutes']].concat(Object.entries(AGENCIES));",
     "const all = [['', 'Toutes']].concat(Object.entries(AGENCIES).filter(e => DATA.some(r => r.agency === e[0])));"),
    ("d.querySelector('.s').textContent = 'TEC ' + (AGENCIES[r.agency] || r.agency);",
     "d.querySelector('.s').textContent = (AGENCIES[r.agency] ? 'TEC ' + AGENCIES[r.agency] + ' · ' : '') + r.id;"),
    ("(d.source || 'données')", "(d.source || 'données').replace(/(\\d{4})(\\d{2})(\\d{2})/, '$1-$2-$3')"),
])

edit('ux2.js', [
    ("'#setOv button.on{background:#2d7ff9;border-color:#2d7ff9}'", "'#setOv button.on{background:#2d7ff9 !important;border-color:#2d7ff9 !important}'"),
])
print('patch3 termine, motifs manquants :', missing)
