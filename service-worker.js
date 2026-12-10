const CACHE_NAME = 'site-progress-v2';
const API_CACHE_NAME = 'site-progress-api-v2';

const urlsToCache = [
    '/',
    '/manifest.json'
];

// 1. Install
self.addEventListener('install', event => {
    self.skipWaiting();
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => cache.addAll(urlsToCache))
    );
});

// 2. Fetch
self.addEventListener('fetch', event => {
    // API Calls: Network First, then Cache
    if (event.request.url.includes('/api/')) {
        event.respondWith(
            fetch(event.request).then(networkResponse => {
                return caches.open(API_CACHE_NAME).then(cache => {
                    cache.put(event.request, networkResponse.clone());
                    return networkResponse;
                });
            }).catch(() => {
                return caches.match(event.request);
            })
        );
    }
    // Images: Cache First, then Network
    else if (event.request.url.match(/\.(jpg|jpeg|png|webp)$/)) {
        event.respondWith(
            caches.match(event.request).then(response => {
                if (response) return response;
                return fetch(event.request).then(networkResponse => {
                    return caches.open(CACHE_NAME).then(cache => {
                        cache.put(event.request, networkResponse.clone());
                        return networkResponse;
                    });
                });
            })
        );
    }
    // HTML/JS/CSS: Network First, then Cache
    else {
        event.respondWith(
            fetch(event.request).catch(() => {
                return caches.match(event.request);
            })
        );
    }
});

// 3. Activate
self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(cacheNames => {
            return Promise.all(
                cacheNames.map(cacheName => {
                    if (cacheName !== CACHE_NAME && cacheName !== API_CACHE_NAME) {
                        return caches.delete(cacheName);
                    }
                })
            );
        })
    );
});