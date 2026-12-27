function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

export async function readErrorMessage(response) {
    try {
        const body = await response.json();
        const message = typeof body === 'string' ? body : body.detail;
        return typeof message === 'string' ? message : 'Invalid data';
    } catch {
        return 'Server error';
    }
}

export async function apiRequest(url, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken'),
        },
    };

    if (data) options.body = JSON.stringify(data);

    const response = await fetch(url, options);
    
    if (!response.ok) {
        throw new Error(await readErrorMessage(response));
    }

    const text = await response.text();
    return {
        data: text ? JSON.parse(text) : null,
        status: response.status
    };
}