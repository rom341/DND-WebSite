import { apiRequest } from './base.js';

// The page asked for before the login, or the one the user came from; never another site
export function goToNextPage() {
    const asked = document.querySelector('[name="next"]')?.value;
    const next = new URL(asked || document.referrer || '/', window.location.origin);
    const isOwnPage = next.origin === window.location.origin && !/^\/accounts\/(login|register)\//.test(next.pathname);
    window.location.href = isOwnPage ? next.href : '/';
}

export const AccountAPI = {
    loginUser: (username, password) => apiRequest('/api/accounts/login', 'POST', {
        "username": username,
        "password": password
    }),
    registerUser: (username, email, password, firstname, lastname) => apiRequest('/api/accounts/register', 'POST', {
        "username": username,
        "email": email,
        "password": password,
        "first_name": firstname,
        "last_name": lastname
    }),
    logoutUser: () => apiRequest('/api/accounts/logout', 'POST')
};