import { stateReady } from '../battle_state.js';

async function onLocationSelectChange(event) {
    const battleState = await stateReady;
    try {
        // The forms and lists of the page belong to one location, so the whole page is reloaded
        await battleState.battlefieldAPI.selectLocation(event.target.value);
        window.location.reload();
    } catch (error) {
        window.alert(error.message);
        event.target.value = battleState.selectedLocationData.id;
    }
}

document.getElementById('location-select').addEventListener('change', onLocationSelectChange);
