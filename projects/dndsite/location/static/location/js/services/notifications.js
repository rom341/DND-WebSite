function addToLog(nodes) {
    const messagesLog = document.getElementById('game-messages-log');
    if (!messagesLog) return;
    messagesLog.append(...nodes);
    messagesLog.scrollTop = messagesLog.scrollHeight;
}

export function showMessage(text, isError = false) {
    const message = document.createElement('div');
    message.className = `alert ${isError ? 'alert-danger' : 'alert-success'} p-1 small`;
    message.textContent = text;
    addToLog([message]);
}

// The server sends errors as a ready copy of notification_container.html
export function showServerMessage(html) {
    const received = new DOMParser().parseFromString(html, 'text/html').getElementById('game-messages-log');
    if (received) addToLog([...received.childNodes]);
}
