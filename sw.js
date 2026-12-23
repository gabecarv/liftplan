// App shell: network first with a short wait, so weak gym signal never leaves a blank screen.
// Photos and fonts: cache first, kept across releases.
const C='liftplan-v11',IMG='liftplan-img-v1',EXT='liftplan-ext-v1';
const FILES=['./','./index.html','./manifest.json','./icon.svg','./icon-180.png','./icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>![C,IMG,EXT].includes(k)).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
const keep=(name,req,res)=>{if(res&&(res.ok||res.type==='opaque')){const cp=res.clone();caches.open(name).then(c=>c.put(req,cp)).catch(()=>{});}return res;};
const cacheFirst=(name,req)=>caches.match(req).then(hit=>hit||fetch(req).then(r=>keep(name,req,r)));
self.addEventListener('fetch',e=>{
  const req=e.request;if(req.method!=='GET')return;const u=new URL(req.url);
  if(u.origin!==location.origin){if(/^(fonts\.googleapis\.com|fonts\.gstatic\.com|cdnjs\.cloudflare\.com)$/.test(u.hostname))e.respondWith(cacheFirst(EXT,req));return;}
  if(u.pathname.includes('/images/')){e.respondWith(cacheFirst(IMG,req));return;}
  const nav=req.mode==='navigate';
  e.respondWith((async()=>{
    const saved=()=>caches.match(nav?'./index.html':req);
    const net=fetch(nav?new Request(req.url,{cache:'no-store'}):req).then(r=>{if(r.ok)keep(C,nav?'./index.html':req,r);return r;});
    net.catch(()=>{});
    const wait=new Promise(r=>setTimeout(r,3000,null));
    try{const r=await Promise.race([net,wait]);if(r)return r;}catch(_){}
    return (await saved())||net;
  })());
});
