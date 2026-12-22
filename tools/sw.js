// Service worker: the writer works offline, pages stay fresh when there is a connection.
const SHELL = 'shell-__VERSION__', PAGES = 'pages', IMAGES = 'images', KEEP = [SHELL, PAGES, IMAGES, 'strokes', 'saved'];
const FILES = ['/', '/offline.html', '/assets/pages.css', '/assets/pwa.js', '/assets/hanzi-writer.min.js', '/manifest.webmanifest', '/favicon.ico', '/assets/icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => !KEEP.includes(k)).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

async function store(name, req, res, max) {
  const c = await caches.open(name);
  await c.put(req, res);
  if (max && Math.random() < 0.03) {   // tidy up now and then, not on every request
    const ks = await c.keys(); for (const k of ks.slice(0, Math.max(0, ks.length - max))) await c.delete(k); }
}
async function page(e) {
  const req = e.request, home = new URL(req.url).pathname === '/';
  const saved = await caches.match(req, { ignoreSearch: true });
  const net = fetch(req).then(res => {
    if (res.ok && !res.redirected) e.waitUntil(store(home ? SHELL : PAGES, home ? '/' : req, res.clone(), home ? 0 : 80));
    return res;
  });
  try {
    if (!saved) return await net;
    const slow = new Promise(r => setTimeout(r, 4000, saved));   // weak signal: show the saved copy after 4 s
    net.catch(() => {});
    return await Promise.race([net, slow]);
  } catch (err) { return saved || caches.match('/offline.html'); }
}
async function cacheFirst(e, name, max) {
  const hit = await caches.match(e.request);
  if (hit) return hit;
  const res = await fetch(e.request);
  if (res.ok) e.waitUntil(store(name, e.request, res.clone(), max));
  return res;
}

self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  if (u.hostname === 'cdn.jsdelivr.net' && u.pathname.includes('/hanzi-writer-data')) return e.respondWith(cacheFirst(e, 'strokes'));
  if (u.origin !== location.origin || u.pathname.startsWith('/offline/')) return;
  if (e.request.mode === 'navigate') return e.respondWith(page(e));
  if (/\/worksheets\/(?!custom)/.test(e.request.referrer)) return;      // big sheets load thousands of images: leave them to the browser cache
  if (/^\/(strokes|glyph)\//.test(u.pathname)) return e.respondWith(cacheFirst(e, IMAGES, 300));
  e.respondWith((async () => {                                  // css, js, icons, story pictures: saved copy now, refresh behind
    const hit = await caches.match(e.request);
    const net = fetch(e.request).then(res => { if (res.ok) e.waitUntil(store(hit || u.pathname.startsWith('/assets/') ? SHELL : IMAGES, e.request, res.clone())); return res; });
    if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
    return net;
  })());
});
