// Some actions reload the page: open the same management tab again
const STORAGE_KEY = 'battlefield-tab';

document.addEventListener('DOMContentLoaded', () => {
    const tabs = document.getElementById('managementTabs');
    tabs.addEventListener('show.bs.tab', (event) => sessionStorage.setItem(STORAGE_KEY, event.target.id));

    const saved = document.getElementById(sessionStorage.getItem(STORAGE_KEY));
    if (saved && tabs.contains(saved)) bootstrap.Tab.getOrCreateInstance(saved).show();
});
