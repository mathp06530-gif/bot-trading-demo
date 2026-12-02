// Pas de cache : la page montre toujours les derniers chiffres. Efface les caches de l'ancienne appli.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(k => Promise.all(k.map(c => caches.delete(c)))).then(() => self.clients.claim())));
self.addEventListener("fetch", () => {});
