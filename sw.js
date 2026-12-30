const CACHE='baeum-map-20261230-26';
const SHELL=['./','index.html','list.html','criteria.html','forms.html','forms-sets.html','forms-gugudan.html','forms-dictation.html','forms-hangul.html','forms-math.html','forms-words.html','forms-book.html','forms-plan.html','forms-record.html','forms-life.html','forms-season.html','404.html','ebs.html','english.html','math.html','science.html','reading.html','history.html','creative.html','manifest.json','assets/style.css?v=20261230-26','assets/app.js?v=20261230-26','assets/forms.js?v=20261230-26','assets/form-redirect.js?v=20261230-26','assets/data.js?v=20261230-26','assets/favicon.svg','assets/icon-192.png','assets/icon-512.png','assets/apple-touch-icon.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  const url=new URL(e.request.url);
  if(url.origin!==self.location.origin)return;
  if(e.request.mode==='navigate'){
    e.respondWith(fetch(e.request).then(r=>{if(r.ok){const c=r.clone();caches.open(CACHE).then(x=>x.put(e.request,c));}return r;}).catch(()=>caches.match(e.request).then(r=>r||caches.match((url.pathname.endsWith('/')||url.pathname.endsWith('/index.html'))?'index.html':'404.html')).then(r=>r||caches.match('index.html'))));
    return;
  }
  e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(res=>{if(res.ok){const c=res.clone();caches.open(CACHE).then(x=>x.put(e.request,c));}return res;})));
});
