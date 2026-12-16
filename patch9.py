# patch9.py - GPS speed and OpenStreetMap speed-limit indicator
import pathlib
A = pathlib.Path('app/src/main/assets')
missing = 0

def edit(name, pairs):
    global missing
    p = A / name
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new, 1)
        else:
            missing += 1
            print('!! NON TROUVE dans', name, ':', old[:80])
    p.write_text(s, encoding='utf-8')

edit('index.html', [
    ('<div id="status"', '<div id="speedBox" aria-live="polite"><div class="speed-sign"><span id="speedLimit">—</span><small>km/h</small></div><div class="speed-current"><strong id="speedCurrent">—</strong><span>km/h · vitesse actuelle</span></div><div id="speedHint">Limite selon OpenStreetMap</div></div>\n    <div id="status"'),
    ('<script src="ux5.js"></script>', '<script src="ux5.js"></script>\n<script src="ux6.js"></script>'),
])

edit('app.js', [
    ('onFix(p.coords.latitude, p.coords.longitude, p.coords.accuracy);',
     'onFix(p.coords.latitude, p.coords.longitude, p.coords.accuracy, p.coords.speed);'),
])

UX6 = r'''// ux6.js - current speed and mapped road speed limit (OpenStreetMap)
(function () {
  const style = document.createElement('style');
  style.textContent = `
    #speedBox{display:grid;grid-template-columns:58px 1fr;align-items:center;gap:4px 12px;margin:0 0 8px;padding:7px 10px;border:1px solid #2a2f3a;border-radius:12px;background:#1a1d24}
    .speed-sign{width:54px;height:54px;border:5px solid #e53935;border-radius:50%;background:#fff;color:#111;display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:800;line-height:1}
    #speedLimit{font-size:21px}.speed-sign small{font-size:8px;margin-top:2px}
    .speed-current{display:flex;align-items:baseline;gap:7px}.speed-current strong{font-size:27px;font-variant-numeric:tabular-nums}.speed-current span{font-size:11px;color:#9aa3b2}
    #speedHint{grid-column:2;font-size:10px;color:#9aa3b2}#speedBox.over{border-color:#ff453a;background:#351b1b}#speedBox.over #speedCurrent{color:#ff453a}
  `;
  document.head.appendChild(style);

  let lastQuery = 0, lastLat = null, lastLon = null, limit = null, roadKey = '', alertKey = '';
  const $ = id => document.getElementById(id);
  function dist(a,b,c,d){const r=Math.PI/180,x=(c-a)*r,y=(d-b)*r;return 6371000*2*Math.asin(Math.sqrt(Math.sin(x/2)**2+Math.cos(a*r)*Math.cos(c*r)*Math.sin(y/2)**2));}
  function parseLimit(v){
    if (!v) return null;
    const m=String(v).match(/\d+(?:\.\d+)?/); if(!m) return null;
    let n=Number(m[0]); if(/mph/i.test(v)) n=Math.round(n*1.60934);
    return n>0&&n<=200?Math.round(n):null;
  }
  function nearestLimit(lat,lon){
    const q='[out:json][timeout:10];way(around:45,'+lat+','+lon+')["highway"]["maxspeed"];out tags geom;';
    fetch('https://overpass-api.de/api/interpreter?data='+encodeURIComponent(q),{cache:'no-store'})
      .then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json();})
      .then(data=>{
        let best=null,bd=Infinity;
        (data.elements||[]).forEach(w=>{
          const lim=parseLimit(w.tags&&w.tags.maxspeed); if(!lim||!w.geometry)return;
          for(let i=1;i<w.geometry.length;i++){
            const a=w.geometry[i-1],b=w.geometry[i];
            const d=Math.min(dist(lat,lon,a.lat,a.lon),dist(lat,lon,b.lat,b.lon),dist(lat,lon,(a.lat+b.lat)/2,(a.lon+b.lon)/2));
            if(d<bd){bd=d;best={limit:lim,key:(w.id||'')+':'+lim};}
          }
        });
        if(best&&bd<45){limit=best.limit;roadKey=best.key;}
        else {limit=null;roadKey='';}
        renderSpeed(null);
      }).catch(()=>{ $('speedHint').textContent='Limiti i shpejtësisë nuk u mor nga OpenStreetMap'; });
  }
  function renderSpeed(ms){
    if(!$('speedBox'))return;
    const current=ms==null?null:Math.max(0,Math.round(ms*3.6));
    $('speedCurrent').textContent=current==null?'—':current;
    $('speedLimit').textContent=limit==null?'—':limit;
    const over=current!=null&&limit!=null&&current>limit+5;
    $('speedBox').classList.toggle('over',over);
    $('speedHint').textContent=limit==null?'Kufiri nuk njihet këtu · OpenStreetMap':(over?'Kujdes: mbi kufirin e shpejtësisë':'Kufiri i rrugës · OpenStreetMap');
    if(over&&roadKey&&alertKey!==roadKey&&typeof speak==='function'){
      alertKey=roadKey; speak('Attention, limitation de vitesse '+limit+' kilomètres heure.');
    }
    if(!over)alertKey='';
  }
  const oldFix=window.onFix;
  if(typeof oldFix==='function'){
    window.onFix=function(lat,lon,acc,speed){oldFix.apply(this,arguments);renderSpeed(speed);};
  }
  // onFix is a global lexical function in app.js; wrap it directly.
  const originalFix=onFix;
  onFix=function(lat,lon,acc,speed){
    originalFix.apply(this,arguments);
    if(typeof simTimer!=='undefined'&&simTimer&&typeof simMode!=='undefined'&&simMode) speed=12*[0,1,5,15][simMode];
    renderSpeed(speed);
    if(!lastLat||dist(lastLat,lastLon,lat,lon)>25){
      lastLat=lat;lastLon=lon;
      if(Date.now()-lastQuery>20000){lastQuery=Date.now();nearestLimit(lat,lon);}
    }
  };
})();
window.__ux6Loaded = true;
// END ux6.js
'''
(A / 'ux6.js').write_text(UX6, encoding='utf-8')
print('patch9 termine, motifs manquants :', missing)
if missing:
    raise SystemExit(1)
