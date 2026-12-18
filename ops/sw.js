// Ops floor app: keeps the page on the phone so it opens offline (the page shows its last saved reading).
const V='ops-v9',SHELL=['./','./index.html','./manifest.json','./icon-192.png','./apple-touch-icon.png','./web.html','./map.html'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('ops-')&&k!==V).map(k=>caches.delete(k)))));self.clients.claim()});
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);
  if(u.hostname==='cdnjs.cloudflare.com'&&u.pathname.includes('three')){e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(x=>{const c=x.clone();caches.open(V).then(k=>k.put(e.request,c));return x})));return}
  if(e.request.method!=='GET'||u.origin!==location.origin||!u.pathname.includes('/ops/'))return;
  e.respondWith(fetch(e.request).then(r=>{const c=r.clone();caches.open(V).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request).then(r=>r||caches.match('./index.html'))))});
