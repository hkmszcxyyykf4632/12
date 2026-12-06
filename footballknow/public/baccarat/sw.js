const CACHE_PREFIX = 'fengyi-baccarat-phone-';
const CACHE = CACHE_PREFIX + 'b2e03f81f31b0da6';
const ROOT = new URL('./', self.location.href);
const assets = ['index.html','game.js','baccarat-offline.html','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png'].map(path => new URL(path, ROOT).href);
self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(assets.map(url => new Request(url, {cache:'reload'})));
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    await Promise.all((await caches.keys()).filter(key => key.startsWith(CACHE_PREFIX) && key !== CACHE).map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== ROOT.origin) return;
  const key = url.pathname === ROOT.pathname ? assets[0] : assets.find(asset => new URL(asset).pathname === url.pathname);
  if (!key) return;
  event.respondWith((async () => (await (await caches.open(CACHE)).match(key)) || fetch(event.request))());
});
