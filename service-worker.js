const CACHE_NAME = 'alu-progress-v48'; // Updated version
const urlsToCache = [
    '/',
    '/manifest.json',
    '/al.png'
];

// 1. Install the Service Worker safely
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

// 2. Fetch events — CACHE FIRST for app shell (offline-first)
self.addEventListener('fetch', event => {
    // API calls and form submissions: always go to network
    if (event.request.url.includes('/api/') || event.request.url.includes('/submit')) {
        event.respondWith(fetch(event.request));
        return;
    }

    // Page navigation: serve cached app shell instantly, never wait for Render
    if (event.request.mode === 'navigate') {
        event.respondWith(
            caches.match('/').then(cached => {
                return cached || fetch(event.request);
            })
        );
        return;
    }

    // Static assets (images, manifest, icon): cache first
    event.respondWith(
        caches.match(event.request).then(cached => {
            return cached || fetch(event.request);
        })
    );
});

// 3. Activate and clean old caches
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
        }).then(() => self.clients.claim()) // Force control of the page
    );
});

// 4. Message listener for update
self.addEventListener('message', (event) => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
});