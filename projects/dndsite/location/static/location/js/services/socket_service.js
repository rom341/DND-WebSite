import { showMessage, showServerMessage } from './notifications.js';

const FIRST_RETRY_DELAY = 1000;
const MAX_RETRY_DELAY = 30000;

export function getBattlefieldSocketUrl(lobbyId) {
    // The same server that served the page: ws for local HTTP, wss for HTTPS
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
    return `${protocol}://${window.location.host}/ws/battlefield/${lobbyId}/`;
}

// Events: LOCATION_CHANGED (data of the location), LOBBY_CHANGED (locations or members), RECONNECTED
export class SocketService {
    constructor (url) {
        this.url = url;
        this.socket = null;
        this.events = {};
        this.retryDelay = FIRST_RETRY_DELAY;
        this.wasInterrupted = false;
    }

    get isOpen() {
        return this.socket !== null && this.socket.readyState === WebSocket.OPEN;
    }

    connect() {
        this.socket = new WebSocket(this.url);

        this.socket.onmessage = (event) => {
            // Map updates come as JSON, error messages as ready HTML
            if (event.data.startsWith('{')) {
                const data = JSON.parse(event.data);
                this.publish(data.event || "LOCATION_CHANGED", data);
            } else {
                showServerMessage(event.data);
            }
        }
        this.socket.onopen = () => {
            this.retryDelay = FIRST_RETRY_DELAY;
            if (this.wasInterrupted) {
                this.wasInterrupted = false;
                showMessage("Connected again");
                this.publish("RECONNECTED");
            }
        };
        this.socket.onclose = () => {
            if (!this.wasInterrupted) {
                this.wasInterrupted = true;
                showMessage("Connection lost, reconnecting...", true);
            }
            setTimeout(() => this.connect(), this.retryDelay);
            this.retryDelay = Math.min(this.retryDelay * 2, MAX_RETRY_DELAY);
        };
    }

    subscribe(type, callback) {
        if (!this.events[type]) 
            this.events[type] = [];
        this.events[type].push(callback);
    }

    publish(type, data) {
        (this.events[type] || []).forEach(callback => callback(data));
    }

    send(type, payload) {
        if (this.isOpen) {
            this.socket.send(JSON.stringify(payload));
        } else {
            showMessage("No connection, the action was not sent", true);
        }
    }
}
