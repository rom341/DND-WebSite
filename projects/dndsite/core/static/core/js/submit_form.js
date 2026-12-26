// Forms with data-submit-in-background are sent without leaving the page: the page reloads on success,
// a refusal is shown to the user.
async function submitForm(form) {
    const response = await fetch(form.getAttribute('action'), { method: 'POST', body: new FormData(form) });
    if (!response.ok) {
        const text = (await response.text()).trim();
        const isPlainText = response.status < 500 && text !== '' && !text.startsWith('<');
        throw new Error(isPlainText ? text : 'Server error');
    }
}

document.addEventListener('submit', async (event) => {
    const form = event.target;
    if (!form.matches('[data-submit-in-background]')) return;

    event.preventDefault();
    const button = event.submitter;
    if (button) button.disabled = true; // a double click must not heal twice
    try {
        await submitForm(form);
        window.location.reload();
    } catch (error) {
        window.alert(error.message);
        if (button) button.disabled = false;
    }
});
