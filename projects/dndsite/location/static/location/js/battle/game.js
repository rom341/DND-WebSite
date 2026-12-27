import {Background} from "./background.js"
import {Character} from "./character.js"
import {Viewport} from "./viewport.js"
import {SelectCharacterController} from "../widgets/battle_map_character_selector.js"
import { stateReady } from '../../../battlefield/js/battle_state.js';
import { BattleMediator } from "../services/battle_mediator.js";
import { SocketService, getBattlefieldSocketUrl } from "../services/socket_service.js";
import { GridMath } from "../services/math.js";


class Game {
    constructor(canvasElement, cellWidth, cellHeight, battleState, socketService) {
        this.socketService = socketService;
        this.canvas = canvasElement
        this.battleState = battleState;
        
        this.cellWidth = cellWidth;
        this.cellHeight = cellHeight;
        
        this.reloadLocationData();
        this.reloadCharacterPositions();
        this.initViewport();
        this.initControllers();
        this.context = this.viewport.getContext();
    }
    
    draw() {
        this.viewport.draw();
    }
    
    reloadLocationData() {
        this.selectedLocationData = this.battleState.selectedLocationData;
        this.mapWidth = (this.selectedLocationData.columnsCount + 1) * this.cellWidth; //+1 for labels
        this.mapHeight = (this.selectedLocationData.rowsCount + 1) * this.cellHeight; //+1 for labels
    }
        
    reloadCharacterPositions() {
        const characterPositions = this.selectedLocationData.characterPositions;
        this.characters = characterPositions.map((characterPosition) => new Character(this, characterPosition));
    }
    
    initControllers() {
        this.mediator = new BattleMediator(this, this.socketService);
        this.characterSelectController = new SelectCharacterController();
    }

    initViewport() {
        this.background = new Background(this);

        this.viewport = new Viewport(this, this.canvas);
        //draw grid
        this.viewport.onDrawObserver.subscribe(({ context, visible }) => this.background.draw(context, visible));
        //draw characters
        this.viewport.onDrawObserver.subscribe(({ context, visible }) => {
            this.characters.filter(char => char.isVisible(visible)).forEach(char => char.draw(context));
        });
    }
    
    notifyCharacterMove(characterId, targetRow, targetColumn) {
        this.mediator.handleUserAction("REQUEST_MOVE", {
            name: characterId,
            current_location_id: this.selectedLocationData.id,
            row: targetRow, 
            column: targetColumn
        });
    }

    onCanvasClick(e) {
        if (this.viewport.wasDragged) return; // the end of a drag, not a click

        const clickPos = this.viewport.getMousePosition(e);
        const [col, row] = GridMath.getCellOnCords(this.cellWidth, this.cellHeight, clickPos.x, clickPos.y, true);
        const isOnMap = col >= 0 && row >= 0
            && col < this.selectedLocationData.columnsCount && row < this.selectedLocationData.rowsCount;
        if (!isOnMap) return;

        this.characterSelectController.updateCoords(col, row);
        
        const characterOnPosition = this.selectedLocationData.characterPositions.find(pos => 
            Number(pos.column) === col && Number(pos.row) === row
        );
        
        if (characterOnPosition) {
            this.characterSelectController.setCharacter(characterOnPosition.character_state.character.id);
        }
    }
}

async function runBattleRender() {
    const battleState = await stateReady;
    const socketService = new SocketService(getBattlefieldSocketUrl(battleState.lobbyData.id));
    socketService.connect();
    if (battleState.selectedLocationData.id === -1) {
        // No locations yet: the map appears when the GM creates the first one
        socketService.subscribe("LOBBY_CHANGED", () => window.location.reload());
        socketService.subscribe("RECONNECTED", () => window.location.reload());
        return;
    }
    const canvasElement = document.getElementById("canvas-location-view");

    const cellWidth = 100;
    const cellHeight = 100;

    const game = new Game(canvasElement, cellWidth, cellHeight, battleState, socketService);
    
    canvasElement.addEventListener('click', (e) => {
        game.onCanvasClick(e);
    });

    document.getElementById('move-character-button').addEventListener('click', async (e) => {
        e.preventDefault();
        const selectedCharacterId = game.characterSelectController.getSelectedCharacterId();
        const selectedCell = game.characterSelectController.getSelectedCords();
        if (selectedCharacterId) {
            game.notifyCharacterMove(
                selectedCharacterId,
                selectedCell[1],
                selectedCell[0]
            )
        } else {
            console.warn("Character must be selected");
        }
    });

    game.draw();
}

window.addEventListener('load', async () => {
    await runBattleRender()
});