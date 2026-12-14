// Hub briefing app: keeps the page itself on the phone so it opens offline (with its saved brief).
const V='hb-v4',SHELL=['./','./index.html','./manifest.json','./icon-192.png','./apple-touch-icon.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))));self.clients.claim()});
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
  // newest page first; the saved copy when offline
  e.respondWith(fetch(e.request).then(r=>{const c=r.clone();caches.open(V).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request).then(r=>r||caches.match('./index.html'))))});
// app notifications: "Brief ready" from the hub; tapping it opens the app
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch(_){d={title:'Brief ready',body:e.data?e.data.text():''}}
  e.waitUntil(self.registration.showNotification(d.title||'Brief ready',{body:d.body||'',icon:'icon-192.png',badge:'icon-192.png',tag:'brief',data:{url:d.url||'./'}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(ws=>{for(const w of ws){if('focus' in w){w.navigate&&w.navigate(w.url);return w.focus()}}return clients.openWindow(e.notification.data&&e.notification.data.url||'./')}))});
