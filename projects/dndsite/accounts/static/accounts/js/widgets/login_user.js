import { AccountAPI, goToNextPage } from '../../../core/js/api/account.js';

async function sendLoginUserMessage() {
    const mainContainer = document.getElementById("login-user-widget-content");

    const usernameElement = mainContainer.querySelector('#id_username');
    const passwordElement = mainContainer.querySelector("#id_password");
    await AccountAPI.loginUser(usernameElement.value, passwordElement.value);
    goToNextPage();
}

async function initLoginUserWidget() {
    document.getElementById('login-user-widget-button').addEventListener('click', async (e) => {
        try {
            await sendLoginUserMessage();
        } catch (error) {
            window.alert(error.message);
        }
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    await initLoginUserWidget();
});