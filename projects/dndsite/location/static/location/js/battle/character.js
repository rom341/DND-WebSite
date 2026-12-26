export class Character {
    constructor(game, characterPosition) {
        this.game = game;
        this.id = characterPosition.character_state.character.id;
        this.name = characterPosition.character_state.character.character_name;
        this.row = characterPosition.row;
        this.column = characterPosition.column;

        this.sourceSpriteWidth = 100;
        this.sourceSpriteHeight = 200;
        this.destinationSpriteWidth = game.cellWidth / 2;
        this.destinationSpriteHeight = game.cellHeight;

        this.rowShift = 1;
        this.columnShift = 1;

        this.playerSpriteSheetElement = document.getElementById("player-sprite-sheet");
    }

    draw(context) {
        const columnPosX = (this.column + this.columnShift) * this.game.cellWidth;
        const rowPosY = (this.row + this.rowShift) * this.game.cellHeight;

        context.fillStyle = "red";
        context.fillRect(columnPosX, rowPosY, this.game.cellWidth, this.game.cellHeight);

        const centerX = columnPosX + (this.game.cellWidth - this.destinationSpriteWidth) / 2;
        const centerY = rowPosY + (this.game.cellHeight - this.destinationSpriteHeight) / 2;

        context.drawImage(
            this.playerSpriteSheetElement,
            0, 0, 
            this.sourceSpriteWidth, this.sourceSpriteHeight,
            centerX, centerY, 
            this.destinationSpriteWidth, this.destinationSpriteHeight
        ); 
        this.drawName(context, columnPosX, rowPosY);
    }

    drawName(context, x, y) {
        const height = this.game.cellHeight / 4;
        context.fillStyle = "rgba(0, 0, 0, 0.7)";
        context.fillRect(x, y + this.game.cellHeight - height, this.game.cellWidth, height);
        context.fillStyle = "white";
        context.font = `${height * 0.8}px Arial`;
        context.textAlign = "center";
        context.textBaseline = "middle";
        context.fillText(this.name, x + this.game.cellWidth / 2, y + this.game.cellHeight - height / 2, this.game.cellWidth - 6);
    }

    isVisible(visible) {
        const row = this.row + this.rowShift;
        const column = this.column + this.columnShift;
        return row >= visible.firstRow && row <= visible.lastRow && column >= visible.firstColumn && column <= visible.lastColumn;
    }
}