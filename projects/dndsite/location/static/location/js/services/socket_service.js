export function getBattlefieldSocketUrl(lobbyId) {
    // The same server that served the page: ws for local HTTP, wss for HTTPS
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
    return `${protocol}://${window.location.host}/ws/battlefield/${lobbyId}/`;
}

function showNotification(html) {
    const received = new DOMParser().parseFromString(html, 'text/html').getElementById('game-messages-log');
    const messagesLog = document.getElementById('game-messages-log');
    if (received && messagesLog) {
        messagesLog.append(...received.childNodes);
        messagesLog.scrollTop = messagesLog.scrollHeight;
    }
}

export class SocketService {
    constructor (url) {
        this.url = url;
        this.socket = null;
        this.events = {};
    }

    connect() {
        this.socket = new WebSocket(this.url);

        this.socket.onmessage = (event) => {
            // Map updates come as JSON, error messages as ready HTML
            if (!event.data.startsWith('{')) {
                showNotification(event.data);
                return;
            }

            const message = {
                //type: JSON.parse(event.data).type,
                type: "CHARACTER_MOVED",
                data: JSON.parse(event.data)
            }

            if (this.events[message.type]) {
                this.events[message.type].forEach(callback => {
                    callback(message.data);
                });
            }

        }
        this.socket.onopen = () => console.log("Connected to Server");
        this.socket.onerror = (err) => console.error("Socket Error:", err);
    }

    subscribe(type, callback) {
        if (!this.events[type]) 
            this.events[type] = [];
        this.events[type].push(callback);
    }

    send(type, payload) {
        if (this.socket.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify(payload));
        }
    }
}