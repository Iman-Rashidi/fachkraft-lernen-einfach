const CACHE='ihk-test-fachkraft-security-v15';
const FILM_CACHE='ihk-film-v2';
const FILMS=['film/ihk-fachkraft-diebstahl-film.mp4','film/ihk-fachkraft-pruefung-fa-film.mp4'];
// The films are NOT precached on install; the user saves it explicitly
// with the offline button (or downloads it), so first load stays light.
const FILES=['./','index.html','data-cases.json','data-vocab.json','data-similar.json','data-fa.json','data-crime.json','data-method.json','data-exam-modules.json','data-topic-analysis.json','ihk-test-fachkraft-security.pdf','manifest.webmanifest','icon.svg','film/cover-iman-diebstahl.png','film/cover-iman-pruefung-fa.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting())));
// Keep the film cache across app version bumps so the saved film survives updates.
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE&&k!==FILM_CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 if(e.request.method!=='GET')return;
 const url=new URL(e.request.url);
 const film=FILMS.find(f=>url.pathname.endsWith('/'+f));
 if(film){
  // Serve the fully saved film offline; online range requests go to network
  // untouched so partial (206) responses are never cached.
  e.respondWith(caches.match(film).then(r=>{
   if(r)return r;
   if(e.request.headers.has('range'))return fetch(e.request);
   return fetch(e.request).then(res=>{
    if(res.ok){const copy=res.clone();caches.open(FILM_CACHE).then(c=>c.put(film,copy)).catch(()=>{})}
    return res;
   });
  }));
  return;
 }
 e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(res=>{
  if(res.ok&&!e.request.headers.has('range')){const copy=res.clone();caches.open(CACHE).then(c=>c.put(e.request,copy)).catch(()=>{})}
  return res;
 }).catch(()=>caches.match('index.html'))));
});
