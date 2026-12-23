// The app opens with no connection too, since it records what a person says until the connection is back.
self.addEventListener("install", event => {
  self.skipWaiting();
  event.waitUntil(caches.open("app").then(cache => cache.add("/")));
});
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", event => {
  if (event.request.mode !== "navigate") return;
  event.respondWith((async () => {
    const cache = await caches.open("app");
    try {
      const page = await fetch(event.request);
      if (page.ok) await cache.put("/", page.clone());
      return page.ok ? page : (await cache.match("/")) ?? page;
    } catch (no) {
      const page = await cache.match("/");
      if (page) return page;
      throw no;
    }
  })());
});
