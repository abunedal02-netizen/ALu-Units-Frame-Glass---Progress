const CACHE_NAME = 'shw-progress-v5';
const urlsToCache = ['/', '/manifest.json', '/shw.png'];

self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache =>
            Promise.all(urlsToCache.map(url => cache.add(url).catch(e => console.log('Failed to cache:', url, e))))
        )
    );
});

self.addEventListener('fetch', event => {
    if (event.request.url.includes('/api/') || event.request.url.includes('/submit')) {
        event.respondWith(fetch(event.request));
        return;
    }
    if (event.request.mode === 'navigate') {
        event.respondWith(caches.match('/').then(cached => cached || fetch(event.request)));
        return;
    }
    event.respondWith(caches.match(event.request).then(cached => cached || fetch(event.request)));
});

self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(names =>
            Promise.all(names.map(n => n !== CACHE_NAME ? caches.delete(n) : null))
        ).then(() => self.clients.claim())
    );
});

self.addEventListener('message', event => {
    if (event.data && event.data.type === 'SKIP_WAITING') self.skipWaiting();
});