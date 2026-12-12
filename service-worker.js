const CACHE_NAME = 'alu-progress-v19'; // Updated version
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

// 2. Fetch events
self.addEventListener('fetch', event => {
    // For HTML page navigation, try network first, then cache
    if (event.request.mode === 'navigate') {
        event.respondWith(
            fetch(event.request).catch(() => {
                return caches.match(event.request);
            })
        );
    }
    // For images, manifest, and icon, try cache first
    else if (event.request.url.match(/\.(jpg|jpeg|png|webp|svg)$/) || event.request.url.includes('/manifest.json') || event.request.url.includes('/icon.png')) {
        event.respondWith(
            caches.match(event.request).then(response => {
                return response || fetch(event.request);
            })
        );
    }
    // For everything else
    else {
        event.respondWith(
            fetch(event.request).catch(() => caches.match(event.request))
        );
    }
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