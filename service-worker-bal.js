const CACHE_NAME = 'bal-progress-v23';
const urlsToCache = [
    '/bal',
    '/bal/manifest.json',
    '/bal.png'
];

self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => {
            return Promise.all(
                urlsToCache.map(url => {
                    return cache.add(url).catch(error => {
                        console.log('Failed to cache:', url, error);
                    });
                })
            );
        })
    );
});

self.addEventListener('fetch', event => {
    // API calls and submissions: always go to network
    if (event.request.url.includes('/api/') || event.request.url.includes('/submit')) {
        event.respondWith(fetch(event.request));
        return;
    }

    // Page navigation: serve cached app shell instantly
    if (event.request.mode === 'navigate') {
        event.respondWith(
            caches.match('/bal').then(cached => {
                return cached || fetch(event.request);
            })
        );
        return;
    }

    // Static assets: cache first
    event.respondWith(
        caches.match(event.request).then(cached => {
            return cached || fetch(event.request);
        })
    );
});

self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(cacheNames => {
            return Promise.all(
                cacheNames.map(cacheName => {
                    if (cacheName !== CACHE_NAME) {
                        return caches.delete(cacheName);
                    }
                })
            );
        }).then(() => self.clients.claim())
    );
});

self.addEventListener('message', (event) => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
});