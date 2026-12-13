/* Suivi des affaires : la page est toujours lue en ligne ; la dernière version sert si le réseau manque. */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', (e) => {
  if (e.request.mode !== 'navigate') return;
  e.respondWith(fetch(e.request).then((r) => { const c = r.clone(); caches.open('suivi').then((k) => k.put('./', c)); return r; }).catch(() => caches.match('./')));
});
