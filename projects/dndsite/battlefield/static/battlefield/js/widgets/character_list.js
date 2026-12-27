// The parts of the page rendered by the server that change during a game
const SELECTS = [
    '#location-select',
    '#move-character-request [name="name"]',
    '#heal-character [name="character"]',
    '#remove-character [name="character"]',
    '#add-npc-to-lobby-form [name="entity_base"]',
    '#add-npc-to-lobby-form [name="location"]',
    '#add-character-to-location-widget [name="character_id"]',
    '#add-character-to-location-widget [name="location_id"]',
    '#add-user-to-lobby-widget [name="user_id"]',
];

export async function updateCharacterList(characterPositions) {
    const items = new Map(
        [...document.querySelectorAll('#character-list [data-position-id]')].map(item => [Number(item.dataset.positionId), item])
    );
    const isSameSet = items.size === characterPositions.length && characterPositions.every(position => items.has(position.id));
    if (!isSameSet) {
        await refreshPageParts();
        return;
    }

    characterPositions.forEach(position => {
        const item = items.get(position.id);
        item.querySelector('.character-place').textContent = `(${position.row}:${position.column})`;
        item.querySelector('.current-hit-points').textContent = position.character_state.current_hit_points;
    });
}

export async function refreshPageParts() {
    const response = await fetch(window.location.href);
    if (!response.ok) return;
    const page = new DOMParser().parseFromString(await response.text(), 'text/html');

    const list = document.getElementById('character-list');
    const newList = page.getElementById('character-list');
    if (list && newList) {
        list.querySelectorAll('.accordion-collapse.show').forEach(opened => {
            newList.querySelector(`#${opened.id}`)?.classList.add('show');
        });
        list.replaceWith(newList);
    }

    const users = document.getElementById('users-list');
    const newUsers = page.getElementById('users-list');
    if (users && newUsers) users.replaceWith(newUsers);

    SELECTS.forEach(selector => {
        const select = document.querySelector(selector);
        const newSelect = page.querySelector(selector);
        if (!select || !newSelect) return;
        const chosen = select.value;
        select.replaceChildren(...newSelect.childNodes);
        if ([...select.options].some(option => option.value === chosen)) select.value = chosen;
    });
}
