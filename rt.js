// rt.js - live bus positions and arrival times (GTFS-RT) for the selected line
(function () {
  const VP = '/proxy/api/gtfs/feed/tec/rt/vehicle-position/';
  const TU = '/proxy/api/gtfs/feed/tec/rt/trip-update/';
  const KEYNAME = 'tec_api_key';
  const dec = new TextDecoder('utf-8');
  let apiKey = '', live = true, timer = null, busy = false, tick = 0, ctx = null;
  let vehicles = [], trips = [], tripsLoaded = false, layer = null, sizes = { vp: 0, tu: 0 }, err = '';
  try { apiKey = localStorage.getItem(KEYNAME) || ''; } catch (e) {}

  // ---------- minimal protobuf reader (GTFS-RT) ----------
  function varint(r) {
    let lo = 0, n = 0, mul = 1, i = 0, c;
    do {
      c = r.b[r.p++];
      if (i < 4) lo |= (c & 0x7f) << (7 * i); else if (i === 4) lo |= (c & 0x0f) << 28;
      n += (c & 0x7f) * mul; mul *= 128; i++;
    } while ((c & 0x80) && r.p < r.e);
    return { lo: lo >>> 0, n: n };
  }
  function fields(buf, start, end, fn) {
    const r = { b: buf, p: start, e: end };
    while (r.p < r.e) {
      const tag = varint(r).lo, f = tag >>> 3, w = tag & 7;
      if (w === 0) fn(f, w, varint(r));
      else if (w === 2) { const n = varint(r).n; fn(f, w, { s: r.p, e: r.p + n }); r.p += n; }
      else if (w === 5) { fn(f, w, r.p); r.p += 4; }
      else if (w === 1) { fn(f, w, r.p); r.p += 8; }
      else throw new Error('protobuf : type de champ inconnu ' + w);
    }
  }
  function decodeFeed(ab) {
    const buf = new Uint8Array(ab), dv = new DataView(ab);
    if (buf[0] === 0x7b) throw new Error('la réponse est en JSON, pas en protobuf : ' + dec.decode(buf.subarray(0, 80)));
    const str = x => dec.decode(buf.subarray(x.s, x.e));
    const trip = x => { const t = {}; fields(buf, x.s, x.e, (f, w, v) => {
      if (f === 1) t.id = str(v); else if (f === 5) t.route = str(v); else if (f === 6) t.dir = v.n; }); return t; };
    const veh = x => { const o = { lat: 0, lon: 0 }; fields(buf, x.s, x.e, (f, w, v) => {
      if (f === 1) o.trip = trip(v);
      else if (f === 2) fields(buf, v.s, v.e, (g, w2, p) => { if (g === 1) o.lat = dv.getFloat32(p, true); else if (g === 2) o.lon = dv.getFloat32(p, true); else if (g === 5) o.speed = dv.getFloat32(p, true); });
      else if (f === 5) o.ts = v.n;
      else if (f === 8) fields(buf, v.s, v.e, (g, w2, s) => { if (g === 1) o.id = str(s); else if (g === 2) o.label = str(s); });
    }); return o; };
    const ev = x => { const o = {}; fields(buf, x.s, x.e, (f, w, v) => { if (f === 1) o.d = v.lo | 0; else if (f === 2) o.t = v.n; }); return o; };
    const stu = x => { const o = {}; fields(buf, x.s, x.e, (f, w, v) => {
      if (f === 4) o.id = str(v);
      else if (f === 2) o.arr = ev(v);
      else if (f === 3) o.dep = ev(v); });
      const e = o.arr && o.arr.t ? o.arr : (o.dep || o.arr || {});
      return { id: o.id, t: e.t, d: e.d }; };
    const tu = x => { const o = { stus: [] }; fields(buf, x.s, x.e, (f, w, v) => {
      if (f === 1) o.trip = trip(v); else if (f === 2) o.stus.push(stu(v)); }); return o; };
    const out = { veh: [], tu: [] };
    fields(buf, 0, buf.length, (f, w, v) => {
      if (f !== 2) return;
      fields(buf, v.s, v.e, (g, w2, x) => { if (g === 3) out.tu.push(tu(x)); else if (g === 4) out.veh.push(veh(x)); });
    });
    return out;
  }
  window.__decodeFeed = decodeFeed;

  // ---------- matching with the selected line ----------
  function lineVehicles() {
    const id = ctx.line.id, dir = ctx.pattern.dir;
    const hasRoute = vehicles.some(v => v.trip && v.trip.route === id);
    if (hasRoute) return { mode: 'route', list: vehicles.filter(v => v.trip && v.trip.route === id && (v.trip.dir == null || v.trip.dir === dir)) };
    return { mode: 'pos', list: vehicles.filter(v => v.lat && project(route, v.lat, v.lon, null).dist <= 60) };
  }
  function etaFor(stopId) {
    const now = Date.now() / 1000, ids = new Set(route.stops.map(s => s.id)), res = [];
    for (const t of trips) {
      const tr = t.trip || {};
      if (tr.route) { if (tr.route !== ctx.line.id) continue; if (tr.dir != null && tr.dir !== ctx.pattern.dir) continue; }
      else if (t.stus.filter(s => ids.has(s.id)).length < 3) continue;
      const s = t.stus.find(x => x.id === stopId);
      if (s && s.t && s.t > now - 60) res.push({ t: s.t, d: s.d });
    }
    res.sort((a, b) => a.t - b.t);
    return res.slice(0, 3);
  }
  function delayTxt(d) {
    if (d == null) return '';
    const m = Math.round(d / 60);
    return m >= 1 ? ' (+' + m + ' min de retard)' : (m <= -1 ? ' (' + (-m) + ' min d’avance)' : ' (à l’heure)');
  }
  function hhmm(t) { return new Date(t * 1000).toLocaleTimeString('fr-BE', { hour: '2-digit', minute: '2-digit' }); }

  // ---------- drawing ----------
  function draw() {
    if (!ctx || !window.L || typeof map === 'undefined' || !map) return;
    if (!layer) layer = L.layerGroup().addTo(map);
    layer.clearLayers();
    if (!live || !apiKey) return;
    lineVehicles().list.forEach(v => {
      const icon = L.divIcon({ className: '', html: '<div style="font-size:24px;line-height:24px">🚌</div>', iconSize: [26, 26], iconAnchor: [13, 13] });
      const txt = 'Bus ' + (v.label || v.id || '') + (v.speed ? ' · ' + Math.round(v.speed * 3.6) + ' km/h' : '');
      L.marker([v.lat, v.lon], { icon: icon }).bindPopup(txt).addTo(layer);
    });
  }
  function render() {
    const a = document.getElementById('rtVeh'), b = document.getElementById('rtEta');
    if (!a || !ctx) return;
    a.style.color = ''; b.textContent = '';
    if (!live) { a.textContent = '📡 Données en direct désactivées'; return; }
    if (!apiKey) { a.textContent = '📡 Ajoutez une clé API dans Paramètres pour les horaires en temps réel.'; return; }
    if (err) { a.textContent = '📡 ' + err; a.style.color = '#ff9f0a'; }
    else if (!sizes.vp) { a.textContent = '📡 En attente des données…'; return; }
    else {
      const lv = lineVehicles();
      a.textContent = '📡 ' + lv.list.length + ' bus sur la ligne' + (lv.mode === 'pos' ? ' (par position)' : '') +
        ' · ' + sizes.vp + ' KB' + (sizes.tu ? ' + ' + sizes.tu + ' KB' : '');
    }
    if (!tripsLoaded) { b.textContent = '⏱ En attente des horaires en direct…'; return; }
    const along = nav && nav.along != null ? nav.along : 0;
    const si = route.stops.findIndex(s => s.along >= along - 20);
    if (si < 0) return;
    const e = etaFor(route.stops[si].id);
    b.textContent = '⏱ ' + route.stops[si].name + ' : ' + (e.length ? e.map(x => hhmm(x.t) + delayTxt(x.d)).join(' · ') : 'aucun passage imminent');
  }

  // ---------- network ----------
  async function pull(url) {
    const r = await fetch(url, { headers: { 'X-Api-Key': apiKey }, cache: 'no-store' });
    if (!r.ok) {
      const hint = r.status === 401 || r.status === 403 ? ' (clé absente, invalide ou abonnement requis)' : (r.status === 429 ? ' (trop de requêtes)' : '');
      throw new Error('HTTP ' + r.status + hint);
    }
    const ab = await r.arrayBuffer();
    return { feed: decodeFeed(ab), kb: Math.max(1, Math.round(ab.byteLength / 1024)) };
  }
  async function refresh() {
    if (busy || !live || !ctx || !apiKey) { render(); return; }
    busy = true;
    try {
      const v = await pull(VP); vehicles = v.feed.veh; sizes.vp = v.kb;
      if (tick % 3 === 0) { const t = await pull(TU); trips = t.feed.tu; sizes.tu = t.kb; tripsLoaded = true; }
      tick++; err = '';
    } catch (e) { err = String((e && e.message) || e); }
    busy = false;
    draw(); render();
  }
  function start(line, pattern) {
    stop();
    ctx = { line: line, pattern: pattern };
    vehicles = []; trips = []; tripsLoaded = false; sizes = { vp: 0, tu: 0 }; err = ''; tick = 0;
    render(); refresh();
    timer = setInterval(refresh, 20000);
    window.__rtTimer2 = setInterval(render, 2000);
  }
  function stop() {
    if (timer) { clearInterval(timer); timer = null; }
    if (window.__rtTimer2) { clearInterval(window.__rtTimer2); window.__rtTimer2 = null; }
    if (layer) layer.clearLayers();
    ctx = null;
  }

  // ---------- hooks into app.js ----------
  const _startNav = startNav, _stopAll = stopAll, _drawMap = drawMap;
  startNav = function (line, pattern) { _startNav.apply(this, arguments); start(line, pattern); };
  stopAll = function () { stop(); return _stopAll.apply(this, arguments); };
  drawMap = function () { _drawMap.apply(this, arguments); layer = null; draw(); };

  // ---------- UI: live row + button + key box ----------
  const st = document.createElement('style');
  st.textContent = '.btns button{font-size:13px;padding:11px 2px} #rtRow{font-size:13px;margin:0 0 6px;color:#9aa3b2} #rtEta{margin-top:2px;color:#fff}';
  document.head.appendChild(st);
  const status = document.getElementById('status'), row = document.createElement('div');
  row.id = 'rtRow'; row.innerHTML = '<div id="rtVeh"></div><div id="rtEta"></div>';
  status.parentNode.insertBefore(row, status);
  const bLive = document.createElement('button');
  bLive.id = 'bLive'; bLive.className = 'on'; bLive.textContent = '📡 Données en direct';
  bLive.onclick = function () { live = !live; bLive.classList.toggle('on', live); bLive.textContent = live ? '📡 Données en direct' : '⏸ Direct désactivé'; if (live) refresh(); else draw(); render(); };
  (document.getElementById('rtToggleSlot') || document.querySelector('.btns')).appendChild(bLive);

  const keySlot = document.getElementById('rtKeySlot') || document.querySelector('#s-list header'), kb = document.createElement('div');
  kb.style.cssText = 'margin-top:8px;font-size:13px;color:#9aa3b2';
  kb.innerHTML = '<span id="rtKeyBtn" style="color:#2d7ff9">🔑 Clé API : <b id="rtKeyState"></b></span>' +
    '<div id="rtKeyForm" style="display:none;margin-top:8px"><input id="rtKeyIn" type="text" autocomplete="off" placeholder="Collez votre clé ici" ' +
    'style="width:100%;padding:10px;border-radius:10px;border:1px solid #2a2f3a;background:#1a1d24;color:#fff;font-size:14px">' +
    '<button id="rtKeySave" style="margin-top:6px;padding:9px 16px;border-radius:10px;border:0;background:#2d7ff9;color:#fff;font-size:14px">Enregistrer</button></div>';
  keySlot.innerHTML = '';
  keySlot.appendChild(kb);
  function keyState() { document.getElementById('rtKeyState').textContent = apiKey ? 'enregistrée (…' + apiKey.slice(-4) + ')' : 'non renseignée'; }
  document.getElementById('rtKeyBtn').onclick = function () {
    const f = document.getElementById('rtKeyForm'); f.style.display = f.style.display === 'none' ? 'block' : 'none';
  };
  document.getElementById('rtKeySave').onclick = function () {
    apiKey = document.getElementById('rtKeyIn').value.trim();
    try { localStorage.setItem(KEYNAME, apiKey); } catch (e) {}
    document.getElementById('rtKeyIn').value = '';
    document.getElementById('rtKeyForm').style.display = 'none';
    keyState();
  };
  keyState();

  window.__rtLoaded = true;
})();
// END rt.js
