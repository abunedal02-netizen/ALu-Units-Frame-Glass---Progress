const CACHE_NAME = 'alu-progress-v19';
const urlsToCache = [
    '/',
    '/manifest.json',
    '/al.png'
];

self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => {
            // Try to cache each file individually so one failure doesn't crash the app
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
    // For the HTML page (navigate), always try network first, then cache
    if (event.request.mode === 'navigate') {
        event.respondWith(
            fetch(event.request).catch(() => {
                return caches.match(event.request);
            })
        );
    }
    // For manifest and icon, always try network first, then cache
    else if (event.request.url.includes('/manifest.json') || event.request.url.includes('/icon.png')) {
        event.respondWith(
            fetch(event.request).catch(() => {
                return caches.match(event.request);
            })
        );
    }
    // For images, use cache first (for offline speed)
    else if (event.request.url.match(/\.(jpg|jpeg|png|webp|svg)$/)) {
        event.respondWith(
            caches.match(event.request).then(response => {
                return response || fetch(event.request);
            })
        );
    }
    // For everything else (API calls), network first
    else {
        event.respondWith(
            fetch(event.request).catch(() => caches.match(event.request))
        );
    }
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
        })
    );
});

