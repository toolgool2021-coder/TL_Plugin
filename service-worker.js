'use strict';
const CACHE='tl-plugins-shell-v5.0';
const SHELL=['./','./index.html','./styles.css','./app.js','./manifest.webmanifest','./assets/mark.svg','./assets/favicon.svg','./404.html','./data/catalog.json'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL.map(p=>new Request(p,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('tl-plugins-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==self.location.origin||u.pathname.endsWith('/service-worker.js'))return;
e.respondWith((async()=>{const c=await caches.open(CACHE);const key=u.pathname.endsWith('/data/catalog.json')?new URL('./data/catalog.json',self.registration.scope).href:r;try{const response=await fetch(r,{cache:'no-cache'});if(response.ok){await c.put(key,response.clone());return response}const hit=await c.match(key);return hit||response}catch{const hit=await c.match(key);if(hit)return hit;if(r.mode==='navigate'){const page=await c.match('./index.html');if(page)return page}return new Response('Offline',{status:503})}})())});
