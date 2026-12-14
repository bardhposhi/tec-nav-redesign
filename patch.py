# patch.py - French UI + arrow cursor + route-variant labels, applied at build time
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
    ('lang="sq"', 'lang="fr"'),
    ('>v4<', '>v5<'),
    ('Gabim JS: ', 'Erreur JS : '), ("' (rreshti '", "' (ligne '"), ("banner('Gabim: '", "banner('Erreur : '"),
    ('Kërko linjën (p.sh. 6, Namur, Gare)', 'Rechercher une ligne (ex. 6, Namur, Gare)'),
    ('Duke ngarkuar linjat…', 'Chargement des lignes…'),
    ('Të dhënat: LETEC / Belgian Mobility (CC BY 4.0), orari i 08.12.2026. Harta: © OpenStreetMap. Aplikacion jozyrtar.',
     'Données : LETEC / Belgian Mobility (CC BY 4.0). Carte : © OpenStreetMap. Application non officielle.'),
    ('← Kthehu', '← Retour'),
    ('Po pres GPS…', 'En attente du GPS…'),
    ('🔊 Zëri', '🔊 Voix'), ('📍 Ndiq', '📍 Suivre'), ('▶ Simulim', '▶ Simulation'),
    ('core.js mungon ose është i paplotë. Kontrolloje skedarin core.js në repo.', 'core.js est absent ou incomplet. Vérifiez le fichier core.js.'),
    ('app.js mungon ose është i paplotë. Kontrolloje skedarin app.js në repo.', 'app.js est absent ou incomplet. Vérifiez le fichier app.js.'),
    ('<script src="app.js"></script>', '<script src="app.js"></script>\n<script src="ux.js"></script>'),
])

edit('core.js', [
    ("const sq = d > 0 ? 'djathtas' : 'majtas';", "const sq = d > 0 ? 'droite' : 'gauche';"),
    ("sq: 'Pak ' + sq", "sq: 'Légèrement à ' + sq"),
    ("sq: 'Kthehu ' + sq", "sq: 'Tournez à ' + sq"),
    ("sq: 'Kthim U'", "sq: 'Demi-tour'"),
])

edit('app.js', [
    ("'Të gjitha'", "'Toutes'"),
    ('Asnjë linjë nuk u gjet.', 'Aucune ligne trouvée.'),
    ("'Po shfaqen 150 nga '", "'Affichage de 150 sur '"),
    ("'. Shkruaj më shumë për ta ngushtuar.'", "'. Précisez la recherche.'"),
    ("'Linja '", "'Ligne '"),
    ("'Stacioni i parë'", "'Premier arrêt'"),
    ("'Po pres GPS…'", "'En attente du GPS…'"),
    ("'GPS i dobët (±'", "'GPS faible (±'"),
    ("'pas ' + fmtDist", "'dans ' + fmtDist"),
    ("'Vazhdo drejt'", "'Continuez tout droit'"),
    ("'deri në terminus'", "'jusqu’au terminus'"),
    ("'Stacioni i radhës • '", "'Prochain arrêt • '"),
    ("'Terminusi'", "'Terminus'"),
    ("'Mbërrite në terminus'", "'Arrivé au terminus'"),
    ("'JASHTË RRUGËS ('", "'HORS ITINÉRAIRE ('"),
    ("' m larg linjës)'", "' m de la ligne)'"),
    ("'Në rrugë • mbeten '", "'Sur l’itinéraire • reste '"),
    ("'Ky pajisje s’ka GPS'", "'Cet appareil n’a pas de GPS'"),
    ("(e.message || 'gabim')", "(e.message || 'erreur')"),
    ('▶ Simulim', '▶ Simulation'),
    ('🔇 Zëri', '🔇 Voix'), ('🔊 Zëri', '🔊 Voix'),
    ("'Duke ngarkuar lines.json…'", "'Chargement de lines.json…'"),
    ("'Po lexohet lines.json…'", "'Lecture de lines.json…'"),
    ("'Lexuar '", "'Lu '"), ("' MB, po përpunohet…'", "' Mo, traitement…'"),
    ("'S’u ngarkua lines.json: '", "'Impossible de charger lines.json : '"),
    ("'. Mbyll aplikacionin dhe hape përsëri.'", "'. Fermez puis rouvrez l’application.'"),
    ('Harta s’u ngarkua (kontrollo internetin). Navigimi me zë punon pa hartë.', 'Carte indisponible (vérifiez Internet). Le guidage vocal fonctionne sans carte.'),
    # arrow cursor instead of the red dot
    ("userMarker = L.circleMarker(route.pts[0], { radius: 9, color: '#fff', weight: 3, fillColor: '#ff3b30', fillOpacity: 1 });",
     "if (userMarker) userMarker.remove(); if (nextMarker) nextMarker.remove(); userMarker = makeArrow(route.pts[0]);"),
    ("userMarker.setLatLng([lat, lon]);", "userMarker.setLatLng([lat, lon]); setHeading(lat, lon);"),
])

edit('rt.js', [
    ("'📡 Për kohën reale, shto çelësin API (faqja e parë, 🔑).'", "'📡 Pour le temps réel, ajoutez la clé API (page d’accueil, 🔑).'"),
    ("'📡 Live i fikur'", "'📡 Direct désactivé'"),
    ("'📡 Po pritet feed-i…'", "'📡 En attente du flux…'"),
    ("' autobusë në linjë'", "' bus sur la ligne'"),
    ("' (sipas pozicionit)'", "' (selon la position)'"),
    ("'⏱ Orari live po pritet…'", "'⏱ Horaires en direct en attente…'"),
    ("'asnjë kalim së shpejti'", "'aucun passage prochain'"),
    ("' min vonesë)'", "' min de retard)'"), ("' min përpara)'", "' min d’avance)'"), ("' (në kohë)'", "' (à l’heure)'"),
    ("' (çelësi mungon, është i gabuar ose s’ka abonim)'", "' (clé absente, incorrecte ou sans abonnement)'"),
    ("' (shumë kërkesa)'", "' (trop de requêtes)'"),
    ("'përgjigja është JSON, jo protobuf: '", "'la réponse est du JSON, pas du protobuf : '"),
    ("'protobuf: tip i panjohur '", "'protobuf : type inconnu '"),
    ("'Autobusi '", "'Bus '"),
    ("'📡 Live'", "'📡 Direct'"),
    ('🔑 Çelësi API: ', '🔑 Clé API : '),
    ('Ngjit çelësin këtu', 'Collez la clé ici'),
    ('>Ruaj<', '>Enregistrer<'),
    ("'ruajtur (…'", "'enregistrée (…'"),
    ("'nuk është vendosur'", "'non définie'"),
])

UX = r'''// ux.js - arrow cursor with heading, readable route variants
let lastFix = null, rot = 0;
function makeArrow(ll) {
  lastFix = null; rot = 0;
  const html = '<div id="uarrow" style="width:36px;height:36px;transition:transform .35s linear">' +
    '<svg viewBox="0 0 36 36" width="36" height="36"><path d="M18 2 L31 32 L18 24.5 L5 32 Z" fill="#ff3b30" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/></svg></div>';
  return L.marker(ll, { icon: L.divIcon({ className: '', html: html, iconSize: [36, 36], iconAnchor: [18, 18] }), zIndexOffset: 1000, interactive: false });
}
function setHeading(lat, lon) {
  if (!lastFix) { lastFix = [lat, lon]; return; }
  if (hav(lastFix[0], lastFix[1], lat, lon) < 4) return;
  const b = bearing(lastFix[0], lastFix[1], lat, lon);
  rot += ((b - rot % 360 + 540) % 360) - 180;
  lastFix = [lat, lon];
  const el = document.getElementById('uarrow');
  if (el) el.style.transform = 'rotate(' + Math.round(rot) + 'deg)';
}
function routeKm(p) {
  let m = 0;
  for (let i = 1; i < p.shape.length; i++) m += hav(p.shape[i - 1][0], p.shape[i - 1][1], p.shape[i][0], p.shape[i][1]);
  return m;
}
function pickLine(r) {
  currentLine = r;
  if (r.patterns.length === 1) { startNav(r, r.patterns[0]); return; }
  $('dirTitle').textContent = 'Ligne ' + r.short + ' — ' + r.long;
  const el = $('dirList'); el.innerHTML = '';
  r.patterns.forEach(function (p, i) {
    const b = document.createElement('button'); b.className = 'btn';
    const a = p.stops[0] ? p.stops[0][1] : '?', z = p.stops.length ? p.stops[p.stops.length - 1][1] : '?';
    b.textContent = a + '  →  ' + z + '  (' + p.stops.length + ' arrêts, ' + fmtDist(routeKm(p)) + ')';
    b.onclick = function () { startNav(r, p); };
    el.appendChild(b);
  });
  show('s-dir');
}
window.__uxLoaded = true;
// END ux.js
'''
(A / 'ux.js').write_text(UX, encoding='utf-8')
print('patch termine, motifs manquants :', missing)
