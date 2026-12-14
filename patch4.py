# patch4.py - no false "arrived" when off the line, clear off-route message, lighter live data, shorter title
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

edit('core.js', [
    ('if (!this.done && pr.along >= r.total - 30)', 'if (!this.done && pr.dist < 60 && pr.along >= r.total - 30)'),
])

edit('app.js', [
    ("  if (st.done) setStatus('Arrivé au terminus', 'ok');\n  else if (st.off) setStatus('HORS ITINÉRAIRE (' + Math.round(st.dist) + ' m de la ligne)', 'bad');",
     "  if (st.off) {\n    $('manIco').textContent = '⚠'; $('manTxt').textContent = 'Rejoignez la ligne'; $('manSub').textContent = 'à ' + fmtDist(st.dist) + ' de l’itinéraire';\n    setStatus('HORS ITINÉRAIRE (' + Math.round(st.dist) + ' m de la ligne)', 'bad');\n  }\n  else if (st.done) setStatus('Arrivé au terminus', 'ok');"),
])

edit('rt.js', [
    ('if (tick % 3 === 0) {', 'if (Date.now() - (window.__lastTu || 0) > 110000) { window.__lastTu = Date.now();'),
    ('tripsLoaded = false; sizes', 'tripsLoaded = false; window.__lastTu = 0; sizes'),
])

edit('index.html', [
    ('>v6<', '>v6.1<'),
    ('</head>', '<style>#top .ttl{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;flex:1}</style></head>'),
])
print('patch4 termine, motifs manquants :', missing)
