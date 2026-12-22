self.addEventListener("fetch", e => {
  if (e.request.mode === "navigate")
    e.respondWith(fetch(e.request).catch(() => new Response("You are offline.")));
});
