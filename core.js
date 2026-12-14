// ==CORE_START==
const RAD = Math.PI / 180;
const EARTH = 6371000;

function hav(la1, lo1, la2, lo2) {
  const dLa = (la2 - la1) * RAD, dLo = (lo2 - lo1) * RAD;
  const x = Math.sin(dLa / 2) ** 2 + Math.cos(la1 * RAD) * Math.cos(la2 * RAD) * Math.sin(dLo / 2) ** 2;
  return 2 * EARTH * Math.asin(Math.sqrt(x));
}
function bearing(la1, lo1, la2, lo2) {
  const y = Math.sin((lo2 - lo1) * RAD) * Math.cos(la2 * RAD);
  const x = Math.cos(la1 * RAD) * Math.sin(la2 * RAD) - Math.sin(la1 * RAD) * Math.cos(la2 * RAD) * Math.cos((lo2 - lo1) * RAD);
  return (Math.atan2(y, x) / RAD + 360) % 360;
}
function projSeg(pts, i, lat, lon) {
  const k = Math.cos(lat * RAD);
  const ax = pts[i][1] * k * 111320, ay = pts[i][0] * 110540;
  const bx = pts[i + 1][1] * k * 111320, by = pts[i + 1][0] * 110540;
  const px = lon * k * 111320, py = lat * 110540;
  const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
  let t = L2 ? ((px - ax) * dx + (py - ay) * dy) / L2 : 0;
  t = Math.max(0, Math.min(1, t));
  return { t, dist: Math.hypot(px - (ax + t * dx), py - (ay + t * dy)) };
}
// best segment between along-range [lo, hi], starting at segment index segFrom
function scanRoute(route, lat, lon, lo, hi, segFrom) {
  const n = route.pts.length;
  let best = null;
  for (let i = segFrom || 0; i < n - 1; i++) {
    if (route.cum[i + 1] < lo) continue;
    if (route.cum[i] > hi) break;
    const r = projSeg(route.pts, i, lat, lon);
    if (!best || r.dist < best.dist) best = { seg: i, t: r.t, dist: r.dist };
  }
  if (best) best.along = route.cum[best.seg] + best.t * (route.cum[best.seg + 1] - route.cum[best.seg]);
  return best;
}
function project(route, lat, lon, hint) {
  let best = null;
  if (hint != null) best = scanRoute(route, lat, lon, hint - 300, hint + 2500, 0);
  if (!best || best.dist > 80) best = scanRoute(route, lat, lon, -1, Infinity, 0);
  return best;
}
function posAt(route, along) {
  const a = Math.max(0, Math.min(route.total, along));
  let i = 0;
  while (i < route.pts.length - 2 && route.cum[i + 1] < a) i++;
  const len = route.cum[i + 1] - route.cum[i] || 1;
  const t = (a - route.cum[i]) / len;
  return [route.pts[i][0] + t * (route.pts[i + 1][0] - route.pts[i][0]),
          route.pts[i][1] + t * (route.pts[i + 1][1] - route.pts[i][1])];
}
function walkIdx(route, i, dir, d) {
  const n = route.pts.length;
  let j = i;
  while (j + dir >= 0 && j + dir < n && Math.abs(route.cum[j] - route.cum[i]) < d) j += dir;
  return j;
}
function findMans(route) {
  const { pts, cum } = route, n = pts.length, cand = [];
  for (let i = 1; i < n - 1; i++) {
    const a = walkIdx(route, i, -1, 20), b = walkIdx(route, i, 1, 20);
    if (a === i || b === i) continue;
    const bin = bearing(pts[a][0], pts[a][1], pts[i][0], pts[i][1]);
    const bout = bearing(pts[i][0], pts[i][1], pts[b][0], pts[b][1]);
    const d = ((bout - bin + 540) % 360) - 180;
    if (Math.abs(d) >= 30) cand.push({ i, d });
  }
  const mans = [];
  let k = 0;
  while (k < cand.length) {
    let e = k;
    while (e + 1 < cand.length && cum[cand[e + 1].i] - cum[cand[e].i] <= 40) e++;
    const first = cand[k].i, last = cand[e].i;
    const a = walkIdx(route, first, -1, 30), b = walkIdx(route, last, 1, 30);
    if (a !== first && b !== last) {
      const bin = bearing(pts[a][0], pts[a][1], pts[first][0], pts[first][1]);
      const bout = bearing(pts[last][0], pts[last][1], pts[b][0], pts[b][1]);
      const d = ((bout - bin + 540) % 360) - 180;
      if (Math.abs(d) >= 35) mans.push({ along: (cum[first] + cum[last]) / 2, delta: d });
    }
    k = e + 1;
  }
  return mans;
}
function buildRoute(p) {
  const pts = p.shape, cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + hav(pts[i - 1][0], pts[i - 1][1], pts[i][0], pts[i][1]));
  const route = { pts, cum, total: cum[cum.length - 1], stops: [], mans: [] };
  let segFrom = 0, prevAlong = 0;
  for (const s of p.stops) {
    let pr = scanRoute(route, s[2], s[3], 0, prevAlong + 4000, segFrom);
    if (!pr || pr.dist > 60) {
      const far = scanRoute(route, s[2], s[3], 0, Infinity, segFrom);
      if (far && (!pr || far.dist < pr.dist)) pr = far;
    }
    if (!pr) pr = { along: prevAlong, dist: 9999, seg: segFrom };
    if (pr.along < prevAlong) pr.along = prevAlong;
    route.stops.push({ id: s[0], name: s[1], lat: s[2], lon: s[3], along: pr.along, off: pr.dist });
    segFrom = pr.seg;
    prevAlong = pr.along;
  }
  route.mans = findMans(route);
  return route;
}
function manKind(d) {
  const side = d > 0 ? 'droite' : 'gauche';
  const sq = d > 0 ? 'djathtas' : 'majtas';
  const a = Math.abs(d);
  if (a < 60) return { fr: 'tournez légèrement à ' + side, sq: 'Pak ' + sq, ico: d > 0 ? '↗' : '↖' };
  if (a < 135) return { fr: 'tournez à ' + side, sq: 'Kthehu ' + sq, ico: d > 0 ? '➡' : '⬅' };
  return { fr: 'faites demi-tour', sq: 'Kthim U', ico: '↩' };
}
function fmtDist(m) {
  if (m >= 1000) return (m / 1000).toFixed(1).replace('.', ',') + ' km';
  return Math.round(m / 10) * 10 + ' m';
}
function Navigator(route, say) {
  this.r = route; this.say = say;
  this.along = null; this.offCount = 0; this.offSpoken = false; this.done = false;
  this.spoken = new Set();
}
Navigator.prototype.update = function (lat, lon) {
  const r = this.r;
  const pr = project(r, lat, lon, this.along);
  this.along = pr.along;
  if (pr.dist > 60) this.offCount++;
  else if (pr.dist < 40) { this.offCount = 0; this.offSpoken = false; }
  const off = this.offCount >= 3;
  if (off && !this.offSpoken) { this.offSpoken = true; this.say('Vous êtes hors itinéraire.'); }

  let si = r.stops.findIndex(s => s.along >= pr.along - 20);
  let distStop = null;
  if (si >= 0) distStop = Math.max(0, r.stops[si].along - pr.along);
  let mi = r.mans.findIndex(m => m.along > pr.along - 10);
  let distMan = null, man = null;
  if (mi >= 0) { man = r.mans[mi]; distMan = Math.max(0, man.along - pr.along); }

  if (!off) {
    if (si >= 0 && distStop <= 300 && !this.spoken.has('s' + si)) {
      this.spoken.add('s' + si);
      this.say('Prochain arrêt : ' + r.stops[si].name);
    }
    if (man) {
      const kind = manKind(man.delta);
      if (distMan <= 60 && !this.spoken.has('m' + mi + 'b')) {
        this.spoken.add('m' + mi + 'a'); this.spoken.add('m' + mi + 'b');
        this.say('Maintenant, ' + kind.fr);
      } else if (distMan <= 250 && !this.spoken.has('m' + mi + 'a')) {
        this.spoken.add('m' + mi + 'a');
        this.say('Dans ' + (Math.round(distMan / 50) * 50) + ' mètres, ' + kind.fr);
      }
    }
    if (!this.done && pr.along >= r.total - 30) { this.done = true; this.say('Vous êtes arrivé au terminus.'); }
  }
  return { along: pr.along, dist: pr.dist, off, si, distStop, mi, man, distMan, remaining: r.total - pr.along, done: this.done };
};
// ==CORE_END==

window.__coreLoaded = true;
// END core.js
