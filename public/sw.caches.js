// Retire the previous theme's worker for visitors who still have it registered.
self.addEventListener("install", event => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", event => {
  event.waitUntil(caches.delete("rundocs/jekyll-rtd-theme@2.0.10")
    .then(() => self.registration.unregister()));
});
