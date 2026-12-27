// Forms with data-submit-in-background are sent without leaving the page, a refusal is shown to the user.
// The page reloads after an action unless a listener shows the result itself and calls preventDefault()
export function finishAction(message) {
    const event = new CustomEvent('action-finished', { detail: message, cancelable: true });
    if (document.dispatchEvent(event)) window.location.reload();
}

async function submitForm(form) {
    const response = await fetch(form.getAttribute('action'), { method: 'POST', body: new FormData(form) });
    if (!response.ok) {
        const text = (await response.text()).trim();
        const isPlainText = response.status < 500 && text !== '' && !text.startsWith('<');
        throw new Error(isPlainText ? text : 'Server error');
    }
    return response.text();
}

document.addEventListener('submit', async (event) => {
    const form = event.target;
    if (!form.matches('[data-submit-in-background]')) return;

    event.preventDefault();
    if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) return;
    const button = event.submitter;
    if (button) button.disabled = true; // a double click must not heal twice
    try {
        finishAction(await submitForm(form));
    } catch (error) {
        window.alert(error.message);
    } finally {
        if (button) button.disabled = false;
    }
});
