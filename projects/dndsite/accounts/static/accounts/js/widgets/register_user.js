import { AccountAPI } from '../../../core/js/api/account.js';

async function sendRegisterUserMessage() {
    const mainContainer = document.getElementById("register-user-widget-content");

    const usernameElement = mainContainer.querySelector('#id_username');
    const emailElement = mainContainer.querySelector('#id_email');
    const password1Element = mainContainer.querySelector("#id_password1");
    const password2Element = mainContainer.querySelector("#id_password2");
    const firstnameElement = mainContainer.querySelector('#id_first_name');
    const lastnameElement = mainContainer.querySelector('#id_last_name');
    if (password1Element.value !== password2Element.value) {
        window.alert("Passwords do not match");
        return;
    }

    await AccountAPI.registerUser(
        usernameElement.value, 
        emailElement.value, 
        password1Element.value,
        firstnameElement.value,
        lastnameElement.value
    );

    // go to previous page
    const nextUrl = document.referrer || '/';
    window.location.href = nextUrl;
}

async function initRegisterUserWidget() {
    document.getElementById('register-user-widget-button').addEventListener('click', async (e) => {
        try {
            await sendRegisterUserMessage();
        } catch (error) {
            window.alert(error.message);
        }
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    await initRegisterUserWidget();
});