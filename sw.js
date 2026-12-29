// App shell: network first with a short wait, so weak gym signal never leaves a blank screen.
// Photos and fonts: cache first, kept across releases.
const C='liftplan-v128',IMG='liftplan-img-v1',EXT='liftplan-ext-v1',CAL='liftplan-cal',BADGE='liftplan-badge';
const FILES=['./','./index.html','./calendar.html','./weigh-in.html','./coach.html','./qrcode.js','./manifest.json','./icon.svg','./icon-180.png','./icon-192.png','./icon-512.png','./icons/squat.png','./icons/run.png','./icons/bike.png','./icons/row.png','./icons/pull.png','./icons/dead.png','./sounds/bell.mp3','./sounds/clapper.mp3'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>![C,IMG,EXT,CAL,BADGE].includes(k)).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
const keep=(name,req,res)=>{if(res&&(res.ok||res.type==='opaque')){const cp=res.clone();caches.open(name).then(c=>c.put(req,cp)).catch(()=>{});}return res;};
const cacheFirst=(name,req)=>caches.match(req).then(hit=>hit||fetch(req).then(r=>keep(name,req,r)));
self.addEventListener('fetch',e=>{
  const req=e.request;if(req.method!=='GET')return;const u=new URL(req.url);
  if(u.origin!==location.origin){if(/^(fonts\.googleapis\.com|fonts\.gstatic\.com|cdnjs\.cloudflare\.com)$/.test(u.hostname))e.respondWith(cacheFirst(EXT,req));return;}
  if(u.pathname.includes('/images/')){e.respondWith(cacheFirst(IMG,req));return;}
  if(u.pathname.endsWith('/cal/LiftPlan.ics')){e.respondWith(caches.open(CAL).then(c=>c.match(u.origin+u.pathname)).then(r=>r||new Response('Not found',{status:404})));return;}
  const nav=req.mode==='navigate',own=u.pathname.match(/\/(calendar|weigh-in|coach)\.html$/),shell=own?`./${own[1]}.html`:'./index.html';
  e.respondWith((async()=>{
    const saved=()=>caches.match(nav?shell:req);
    const net=fetch(nav?new Request(req.url,{cache:'no-store'}):req).then(r=>{if(r.ok)keep(C,nav?shell:req,r);return r;});
    net.catch(()=>{});
    const wait=new Promise(r=>setTimeout(r,3000,null));
    try{const r=await Promise.race([net,wait]);if(r)return r;}catch(_){}
    return (await saved())||net;
  })());
});
// Set-timer notifications. A new one replaces the last, so they don't pile up.
// The icon number counts rounds the same way as roundsLeft in index.html.
const badge=async()=>{try{if(!self.navigator.setAppBadge)return;const r=await(await caches.open(BADGE)).match('./badge');if(!r)return;const {left}=await r.json(),now=Date.now();if(!left.length)return;await self.navigator.setAppBadge(left.filter(t=>t>now).length+(left.some(t=>t<=now)?1:0));}catch(_){}};
self.addEventListener('push',e=>{let d={};try{d=e.data.json();}catch(_){}e.waitUntil(Promise.all([badge(),self.registration.showNotification(d.title||'Time for a set',{body:d.body||'Tap to log it.',icon:'./icon-180.png',tag:'liftplan-set',renotify:true})]));});
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(l=>{const c=l.find(x=>!/(calendar|weigh-in|coach)\.html/.test(x.url));return c?c.focus():self.clients.openWindow('./');}));});
