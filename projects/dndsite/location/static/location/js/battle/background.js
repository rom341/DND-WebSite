export class Background {
    constructor(game) {
        this.game = game;
        this.gridLineWidth = 6;
    }

    // Only the visible cells are drawn, so the size of the map does not matter
    draw(context, visible) {
        this.drawGridLabels(context, visible);
        this.drawGrid(context, visible);
    }

    drawGridLabels(context, visible) {
        const { cellWidth, cellHeight } = this.game;
        context.fillStyle = "rgba(255, 255, 255, 1)"; 
        context.font = "30px Arial"; 
        context.textAlign = "center";
        context.textBaseline = "middle";

        // Row 0 and column 0 of the picture hold the labels
        if (visible.firstColumn === 0) {
            for (let row = Math.max(1, visible.firstRow); row <= visible.lastRow; row++) {
                context.fillText(row - 1, cellWidth / 2, (row + 0.5) * cellHeight);
            }
        }
        if (visible.firstRow === 0) {
            for (let column = Math.max(1, visible.firstColumn); column <= visible.lastColumn; column++) {
                context.fillText(column - 1, (column + 0.5) * cellWidth, cellHeight / 2);
            }
        }
    }

    drawGrid(context, visible) {
        const { cellWidth, cellHeight, mapWidth, mapHeight } = this.game;
        const lineWidth = Math.max(this.gridLineWidth, visible.pixel); // at least one pixel when zoomed out
        const left = visible.firstColumn * cellWidth;
        const top = visible.firstRow * cellHeight;
        const right = Math.min(mapWidth, (visible.lastColumn + 1) * cellWidth);
        const bottom = Math.min(mapHeight, (visible.lastRow + 1) * cellHeight);

        context.fillStyle = "black";
        for (let y = Math.max(cellHeight, top); y <= bottom; y += cellHeight) {
            context.fillRect(left, y - lineWidth / 2, right - left, lineWidth);
        }
        for (let x = Math.max(cellWidth, left); x <= right; x += cellWidth) {
            context.fillRect(x - lineWidth / 2, top, lineWidth, bottom - top);
        }
    }
}
