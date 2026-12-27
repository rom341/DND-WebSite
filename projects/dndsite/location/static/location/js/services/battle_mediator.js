import { stateReady, updateLocationData } from '../../../battlefield/js/battle_state.js';
import { refreshPageParts, updateCharacterList } from '../../../battlefield/js/widgets/character_list.js';
import { showMessage } from './notifications.js';

export class BattleMediator {
    constructor (game, socketService) {
        this.game = game;
        this.socketService = socketService;
        
        this.bindEvents();
    }

    bindEvents() {
        this.socketService.subscribe("LOCATION_CHANGED", (data) => this.onLocationChanged(data));

        this.socketService.subscribe("LOBBY_CHANGED", () => refreshPageParts());

        // Changes made while the connection was lost
        this.socketService.subscribe("RECONNECTED", async () => {
            const battleState = await stateReady;
            this.onLocationChanged(await battleState.battlefieldAPI.getLocation(battleState.selectedLocationData.id));
            await refreshPageParts();
        });

        // Healing, NPCs and new characters come back through the socket, the page need not reload
        document.addEventListener('action-finished', async (event) => {
            if (!this.socketService.isOpen) return;
            event.preventDefault();
            showMessage(event.detail);
            await refreshPageParts();
        });
    }

    async onLocationChanged(data) {
        const battleState = await stateReady;
        updateLocationData(data);
        if (data.id !== battleState.selectedLocationData.id) return;

        this.game.reloadLocationData();
        this.game.reloadCharacterPositions();
        this.game.draw();
        await updateCharacterList(battleState.selectedLocationData.characterPositions);
    }

    handleUserAction(type, data) {        
        if (type === 'REQUEST_MOVE') {
            this.socketService.send('REQUEST_MOVE', data);
        }
    }
}
