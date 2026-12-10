const CACHE_NAME = 'alu-progress-v2'; // Changed version name to force an update

// These are the core files we want to save on the phone for instant loading
const urlsToCache = [
    '/',
    '/manifest.json'
];

// Listen for a message from the page to skip waiting and update
self.addEventListener('message', (event) => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
});

// 2. Fetch events
self.addEventListener('fetch', event => {
    // If the app is trying to load the HTML page itself (or manifest)
    if (event.request.mode === 'navigate' || event.request.url.includes('/manifest.json')) {
        event.respondWith(
            caches.match(event.request).then(cachedResponse => {
                // If we have it in cache, return it instantly! (No network wait)
                if (cachedResponse) {
                    return cachedResponse;
                }
                // If not, go to the network
                return fetch(event.request);
            })
        );
    }
    // For images, use Cache First
    else if (event.request.url.match(/\.(jpg|jpeg|png|webp|svg)$/)) {
        event.respondWith(
            caches.match(event.request).then(response => {
                if (response) return response;
                return fetch(event.request);
            })
        );
    }
    // For everything else (API calls, etc), try network then cache
    else {
        event.respondWith(
            fetch(event.request).catch(() => {
                return caches.match(event.request);
            })
        );
    }
});

// 3. Clean up old caches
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