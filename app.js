// ================= UI =================
const AGENCIES = { B: 'Brabant Wallon', C: 'Charleroi', H: 'Hainaut', L: 'Liège-Verviers', N: 'Namur-Luxembourg' };
const VOICE_LANG = 'fr-FR';
const $ = id => document.getElementById(id);
let DATA = [], agencyFilter = '', currentLine = null, nav = null, route = null;
let map = null, routeLayer = null, userMarker = null, nextMarker = null, follow = true, voiceOn = true;
let watchId = null, simTimer = null, simMode = 0, simAlong = 0;
let settingsReturnTo = 's-list';

try { if (localStorage.getItem('voice') === '0') voiceOn = false; } catch (e) {}

function norm(s) { return (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
function regionOf(r) {
  const match = String(r.id || '').match(/:(B|C|H|L|N)\w+/);
  return match ? match[1] : '';
}
function show(id) {
  ['s-list', 's-dir', 's-nav', 's-settings'].forEach(x => $(x).classList.toggle('hidden', x !== id));
  if (id === 's-nav' && map) setTimeout(() => map.invalidateSize(), 100);
}
function openSettings(from) {
  settingsReturnTo = from || (!$('s-nav').classList.contains('hidden') ? 's-nav' : 's-list');
  show('s-settings');
  syncSettingsVoice();
}
window.openSettings = openSettings;
function syncSettingsVoice() {
  const b = $('settingsVoice');
  if (!b) return;
  b.textContent = voiceOn ? 'Activées' : 'Désactivées';
  b.classList.toggle('on', voiceOn);
}
function setPanelCompact(compact) {
  $('s-nav').classList.toggle('compact', compact);
  $('panelToggle').setAttribute('aria-expanded', String(!compact));
  $('panelToggleText').textContent = compact ? 'Afficher les instructions' : 'Réduire le panneau';
  $('panelToggle').querySelector('.chev').textContent = compact ? '⌃' : '⌄';
  if (map) setTimeout(() => map.invalidateSize(), 220);
}
$('panelToggle').addEventListener('click', () => setPanelCompact(!$('s-nav').classList.contains('compact')));

function speak(t) {
  $('say').textContent = '🔊 ' + t;
  if (!voiceOn) return;
  try { if (window.Android && Android.speak) { Android.speak(t, VOICE_LANG); return; } } catch (e) {}
  try { const u = new SpeechSynthesisUtterance(t); u.lang = VOICE_LANG; speechSynthesis.cancel(); speechSynthesis.speak(u); } catch (e) {}
}

// ---- line list ----
function renderChips() {
  const el = $('chips'); el.innerHTML = '';
  const all = [['', 'Toutes']].concat(Object.entries(AGENCIES));
  all.forEach(([k, v]) => {
    const c = document.createElement('div');
    c.className = 'chip' + (agencyFilter === k ? ' on' : '');
    c.textContent = v;
    c.onclick = () => { agencyFilter = k; renderChips(); renderList(); };
    el.appendChild(c);
  });
}
function renderList() {
  const q = norm($('q').value.trim());
  const el = $('items'); el.innerHTML = '';
  let list = DATA.filter(r => (!agencyFilter || regionOf(r) === agencyFilter) &&
    (!q || norm(r.short).startsWith(q) || norm(r.short + ' ' + r.long).includes(q)));
  if (q) {
    const rk = r => { const sh = norm(r.short); return sh === q ? 0 : (sh.startsWith(q) ? 1 : 2); };
    list = list.map(r => [rk(r), r]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
  }
  if (!list.length) { el.innerHTML = '<div class="msg">Aucune ligne trouvée.</div>'; return; }
  list.slice(0, 150).forEach(r => {
    const d = document.createElement('div'); d.className = 'item';
    d.innerHTML = '<div class="badge"></div><div><div class="t"></div><div class="s"></div></div>';
    d.querySelector('.badge').textContent = r.short;
    d.querySelector('.t').textContent = r.long;
    d.querySelector('.s').textContent = AGENCIES[regionOf(r)] ? 'TEC · ' + AGENCIES[regionOf(r)] : 'TEC';
    d.onclick = () => pickLine(r);
    el.appendChild(d);
  });
  if (list.length > 150) {
    const m = document.createElement('div'); m.className = 'msg';
    m.textContent = 'Affichage de 150 lignes sur ' + list.length + '. Affinez votre recherche.';
    el.appendChild(m);
  }
}
function pickLine(r) {
  currentLine = r;
  if (r.patterns.length === 1) { startNav(r, r.patterns[0]); return; }
  $('dirTitle').textContent = 'Ligne ' + r.short + ' — ' + r.long;
  const el = $('dirList'); el.innerHTML = '';
  r.patterns.forEach(p => {
    const b = document.createElement('button'); b.className = 'btn';
    const a = p.stops[0] ? p.stops[0][1] : '?', z = p.stops.length ? p.stops[p.stops.length - 1][1] : '?';
    b.textContent = a + '  →  ' + z;
    b.onclick = () => startNav(r, p);
    el.appendChild(b);
  });
  show('s-dir');
}

// ---- navigation screen ----
function ensureMap() {
  if (map || !window.L) return;
  map = L.map('map', { zoomControl: false, attributionControl: true });
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© OpenStreetMap' }).addTo(map);
  map.on('dragstart', () => { follow = false; $('bFollow').classList.remove('on'); });
}
function drawMap() {
  ensureMap();
  if (!map || !route) return;
  map.invalidateSize();
  if (routeLayer) routeLayer.remove();
  routeLayer = L.layerGroup().addTo(map);
  const poly = L.polyline(route.pts, { color: '#2d7ff9', weight: 6, opacity: .9 }).addTo(routeLayer);
  route.stops.forEach(s => L.circleMarker([s.lat, s.lon], { radius: 5, color: '#111', weight: 1, fillColor: '#fff', fillOpacity: 1 })
    .bindPopup(s.name).addTo(routeLayer));
  userMarker = L.circleMarker(route.pts[0], { radius: 9, color: '#fff', weight: 3, fillColor: '#ff3b30', fillOpacity: 1 });
  nextMarker = L.circleMarker(route.pts[0], { radius: 10, color: '#ff9f0a', weight: 4, fillOpacity: 0 });
  map.fitBounds(poly.getBounds(), { padding: [30, 30] });
}
function startNav(line, pattern) {
  stopAll();
  route = buildRoute(pattern);
  nav = new Navigator(route, speak);
  const first = pattern.stops[0] ? pattern.stops[0][1] : '', last = pattern.stops.length ? pattern.stops[pattern.stops.length - 1][1] : '';
  $('navTitle').textContent = 'Ligne ' + line.short + ' → ' + last;
  $('manTxt').textContent = '—'; $('manSub').textContent = ''; $('manIco').textContent = '⬆';
  $('stopTxt').textContent = first; $('stopSub').textContent = 'Premier arrêt';
  $('tripProgressFill').style.width = '0%';
  $('tripRemaining').textContent = 'Sur l’itinéraire';
  $('tripDistance').textContent = fmtDist(route.total);
  setStatus('Recherche du signal GPS…', 'warn'); $('say').textContent = '';
  show('s-nav');
  setPanelCompact(false);
  drawMap();
  follow = true; $('bFollow').classList.add('on');
  startGps();
}
function setStatus(t, cls) { const s = $('status'); s.textContent = t; s.className = cls; }
function onFix(lat, lon, acc) {
  if (!nav) return;
  if (acc && acc > 80) { setStatus('Signal GPS faible (±' + Math.round(acc) + ' m)', 'warn'); return; }
  const st = nav.update(lat, lon);
  if (map && userMarker) {
    if (!map.hasLayer(userMarker)) userMarker.addTo(map);
    userMarker.setLatLng([lat, lon]);
    if (follow) map.setView([lat, lon], Math.max(map.getZoom(), 16), { animate: false });
  }
  if (st.man) {
    const k = manKind(st.man.delta);
    $('manIco').textContent = k.ico;
    $('manTxt').textContent = k.fr.charAt(0).toUpperCase() + k.fr.slice(1);
    $('manSub').textContent = 'dans ' + fmtDist(st.distMan);
  } else { $('manIco').textContent = '⬆'; $('manTxt').textContent = 'Continuez tout droit'; $('manSub').textContent = 'jusqu’au terminus'; }
  if (st.si >= 0) {
    const s = route.stops[st.si];
    $('stopTxt').textContent = s.name;
    $('stopSub').textContent = 'Prochain arrêt • ' + fmtDist(st.distStop) + ' • ' + (st.si + 1) + '/' + route.stops.length;
    if (map && nextMarker) { if (!map.hasLayer(nextMarker)) nextMarker.addTo(map); nextMarker.setLatLng([s.lat, s.lon]); }
  } else { $('stopTxt').textContent = 'Terminus'; $('stopSub').textContent = ''; }
  const progress = route.total ? Math.min(100, Math.max(0, st.along / route.total * 100)) : 0;
  $('tripProgressFill').style.width = progress.toFixed(1) + '%';
  $('tripRemaining').textContent = st.done ? 'Arrivé à destination' : 'Sur l’itinéraire · ' + Math.round(progress) + '%';
  $('tripDistance').textContent = st.done ? '0 m' : 'reste ' + fmtDist(st.remaining);
  if (st.done) setStatus('Arrivé au terminus', 'ok');
  else if (st.off) setStatus('HORS ITINÉRAIRE (' + Math.round(st.dist) + ' m de la ligne)', 'bad');
  else setStatus('Sur l’itinéraire • reste ' + fmtDist(st.remaining), 'ok');
}
function startGps() {
  if (!navigator.geolocation) { setStatus('Le GPS n’est pas disponible sur cet appareil', 'bad'); return; }
  const gpsErrors = { 1: 'autorisation refusée', 2: 'position indisponible', 3: 'délai dépassé' };
  watchId = navigator.geolocation.watchPosition(
    p => { if (!simTimer) onFix(p.coords.latitude, p.coords.longitude, p.coords.accuracy); },
    e => setStatus('GPS : ' + (gpsErrors[e.code] || 'erreur inconnue'), 'bad'),
    { enableHighAccuracy: true, maximumAge: 1000, timeout: 20000 });
}
function stopAll() {
  if (watchId != null) { navigator.geolocation.clearWatch(watchId); watchId = null; }
  if (simTimer) { clearInterval(simTimer); simTimer = null; }
  simMode = 0; $('bSim').textContent = '▶ Simulation'; $('bSim').classList.remove('on');
  try { speechSynthesis.cancel(); } catch (e) {}
}
// simulation: drives along the route at 12 m/s x speed
const SIM_SPEEDS = [0, 1, 5, 15];
function cycleSim() {
  if (!route) return;
  simMode = (simMode + 1) % SIM_SPEEDS.length;
  if (simTimer) { clearInterval(simTimer); simTimer = null; }
  if (simMode === 0) { $('bSim').textContent = '▶ Simulation'; $('bSim').classList.remove('on'); return; }
  if (simMode === 1) { simAlong = 0; nav = new Navigator(route, speak); }
  $('bSim').textContent = '⏹ ×' + SIM_SPEEDS[simMode]; $('bSim').classList.add('on');
  simTimer = setInterval(() => {
    simAlong += 12 * SIM_SPEEDS[simMode];
    if (simAlong >= route.total) { simAlong = route.total; }
    const p = posAt(route, simAlong);
    onFix(p[0], p[1], 5);
    if (simAlong >= route.total) { clearInterval(simTimer); simTimer = null; }
  }, 1000);
}

// ---- wiring ----
$('q').addEventListener('input', renderList);
$('dirBack').onclick = () => show('s-list');
$('settingsBack').onclick = () => show(settingsReturnTo);
$('settingsVoice').onclick = () => $('bVoice').click();
$('zoomIn').onclick = () => { if (map) map.zoomIn(); };
$('zoomOut').onclick = () => { if (map) map.zoomOut(); };
$('mapRecenter').onclick = () => {
  if (map && userMarker && map.hasLayer(userMarker)) map.setView(userMarker.getLatLng(), Math.max(map.getZoom(), 16));
  else if (map && routeLayer) map.fitBounds(routeLayer.getBounds(), { padding: [30, 30] });
};
$('navBack').onclick = () => { stopAll(); show(currentLine && currentLine.patterns.length > 1 ? 's-dir' : 's-list'); };
$('bVoice').onclick = () => {
  voiceOn = !voiceOn; $('bVoice').classList.toggle('on', voiceOn);
  $('bVoice').textContent = voiceOn ? '🔊 Voix' : '🔇 Voix';
  try { localStorage.setItem('voice', voiceOn ? '1' : '0'); } catch (e) {}
  syncSettingsVoice();
};
$('bFollow').onclick = () => {
  follow = !follow; $('bFollow').classList.toggle('on', follow);
  if (follow && map && userMarker && map.hasLayer(userMarker)) map.setView(userMarker.getLatLng(), Math.max(map.getZoom(), 16));
};
$('bSim').onclick = cycleSim;
$('bVoice').classList.toggle('on', voiceOn);
$('bVoice').textContent = voiceOn ? '🔊 Voix' : '🔇 Voix';
syncSettingsVoice();

window.handleBack = function () {
  if (!$('s-settings').classList.contains('hidden')) { $('settingsBack').click(); return true; }
  if (!$('s-nav').classList.contains('hidden')) { $('navBack').onclick(); return true; }
  if (!$('s-dir').classList.contains('hidden')) { show('s-list'); return true; }
  return false;
};

const COLL = new Intl.Collator(undefined, { numeric: true });
function stat(t) { $('items').innerHTML = '<div class="msg"></div>'; $('items').firstChild.textContent = t; }
function loadData() {
  stat('Chargement de lines.json…');
  const ctl = new AbortController();
  const to = setTimeout(() => ctl.abort(), 30000);
  fetch('lines.json', { signal: ctl.signal })
    .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); stat('Lecture de lines.json…'); return r.text(); })
    .then(t => { clearTimeout(to); stat((t.length / 1e6).toFixed(1) + ' Mo chargés, traitement…'); return JSON.parse(t); })
    .then(d => {
      DATA = d.routes.slice().sort((a, b) => a.agency === b.agency ? COLL.compare(a.short, b.short) : (a.agency < b.agency ? -1 : 1));
      renderChips(); renderList();
    })
    .catch(e => stat('Impossible de charger lines.json : ' + e + '. Fermez puis relancez l’application.'));
}
function loadLeaflet() {
  const l = document.createElement('link');
  l.rel = 'stylesheet';
  l.href = 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.css';
  document.head.appendChild(l);
  const sc = document.createElement('script');
  sc.src = 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.js';
  sc.onload = () => { if (!$('s-nav').classList.contains('hidden')) drawMap(); };
  sc.onerror = () => {
    $('map').classList.add('map-error');
    $('map').textContent = 'Carte indisponible. Connectez-vous à Internet pour afficher l’itinéraire sur la carte.';
  };
  document.head.appendChild(sc);
}
loadData();
loadLeaflet();

window.__appLoaded = true;
// END app.js
