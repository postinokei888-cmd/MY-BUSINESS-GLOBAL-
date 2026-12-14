
self.addEventListener("install", (event) => {
    self.skipWaiting();
});

self.addEventListener("activate", (event) => {
    event.waitUntil(self.clients.claim());
});

self.addEventListener("push", (event) => {
    let data = {};

    if (event.data) {
        data = event.data.json();
    }

    const titre = data.title || "MY BUSINESS GLOBAL";
    const options = {
        body: data.body || "Vous avez reçu un nouveau message.",
        icon: "/static/icon-192.png",
        badge: "/static/icon-192.png",
        data: {
            url: data.url || "/messagerie"
        }
    };

    event.waitUntil(
        self.registration.showNotification(titre, options)
    );
});

self.addEventListener("notificationclick", (event) => {
    event.notification.close();

    const url = event.notification.data.url || "/messagerie";

    event.waitUntil(
        clients.openWindow(url)
    );
});

