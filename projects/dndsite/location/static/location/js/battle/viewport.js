import { EventObserver } from "../services/event_observer.js";
import { Vector2, Vector2Math } from "../services/math.js";

export class Viewport {
    constructor (game, canvas) {
        this.game = game;
        this.canvas = canvas;
        this.context = this.canvas.getContext("2d");
        this.onDrawObserver = new EventObserver();

        this.zoom = {
            value: 1,
            factor: 1.1,
            max: 2,
            min: 0.2
        }
        this.offset = new Vector2();

        this.drag = {
            startPosition: new Vector2(),
            endPosition: new Vector2(),
            offset: new Vector2(),
            active: false
        }
        this.dragThreshold = 5; // screen pixels, a shaky click is not a drag
        this.mouseDownPosition = new Vector2();
        this.wasDragged = false;

        this.fitCanvasToPage();
        this.showWholeMap();
        this.initEvents();
    }

    // The canvas has the size of its place on the page, not of the map
    fitCanvasToPage() {
        const scale = window.devicePixelRatio || 1;
        this.canvas.width = Math.max(1, Math.round(this.canvas.clientWidth * scale));
        this.canvas.height = Math.max(1, Math.round(this.canvas.clientHeight * scale));
    }

    showWholeMap() {
        const fit = Math.min(1, this.canvas.width / this.game.mapWidth, this.canvas.height / this.game.mapHeight);
        this.zoom.min = Math.min(this.zoom.min, fit);
        this.zoom.value = fit;
    }

    // Rows and columns on the screen, including row 0 and column 0 with the labels
    getVisibleCells() {
        const { cellWidth, cellHeight, mapWidth, mapHeight } = this.game;
        const offset = this.getOffset();
        const right = this.canvas.width / this.zoom.value - offset.x;
        const bottom = this.canvas.height / this.zoom.value - offset.y;
        return {
            firstColumn: Math.max(0, Math.floor(-offset.x / cellWidth)),
            firstRow: Math.max(0, Math.floor(-offset.y / cellHeight)),
            lastColumn: Math.min(mapWidth / cellWidth, Math.ceil(right / cellWidth)) - 1,
            lastRow: Math.min(mapHeight / cellHeight, Math.ceil(bottom / cellHeight)) - 1,
            pixel: 1 / this.zoom.value,
        };
    }

    getContext() {
        return this.context;
    }

    draw() {
        this.context.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.context.save();
        this.scale_context();
        this.translate_context();
        this.onDrawObserver.broadcast({ context: this.context, visible: this.getVisibleCells() });
        this.context.restore();
    }
    
    scale_context() {
        this.context.scale(this.zoom.value, this.zoom.value);
    }

    translate_context() {
        const current_offset = this.getOffset();
        this.context.translate(current_offset.x, current_offset.y);
    }

    initEvents() {
        new ResizeObserver(() => {
            this.fitCanvasToPage();
            this.draw();
        }).observe(this.canvas);
        this.canvas.addEventListener("wheel", this.onMouseWheelScroll.bind(this), { passive: false });
        this.canvas.addEventListener("mousedown", this.onMouseDown.bind(this));
        this.canvas.addEventListener("mousemove", this.onMouseMove.bind(this));
        this.canvas.addEventListener("mouseup", this.onMouseUp.bind(this));
    }

    onMouseWheelScroll(e) {
        e.preventDefault();
        const mouseBefore = this.getMousePosition(e);

        const direction = Math.sign(e.deltaY);
        this.zoom.value *= this.zoom.factor ** -direction;
        this.zoom.value = Math.max(this.zoom.min, Math.min(this.zoom.value, this.zoom.max));

        const mouseAfter = this.getMousePosition(e);

        const diff = Vector2Math.subtract(mouseAfter, mouseBefore);
        this.offset = Vector2Math.add(this.offset, diff);

        this.draw();
    }

    onMouseDown(e) {
        if (e.button == 0) { // left button
            this.mouseDownPosition = new Vector2(e.clientX, e.clientY);
            this.wasDragged = false;
            this.drag.startPosition = this.getMousePosition(e);
            this.drag.active = true;
        }
    }

    onMouseMove(e) {
        if (this.drag.active && !(e.buttons & 1)) { // released outside the canvas
            this.onMouseUp();
        }
        else if (this.drag.active) {
            const moved = Vector2Math.subtract(new Vector2(e.clientX, e.clientY), this.mouseDownPosition);
            if (Math.hypot(moved.x, moved.y) > this.dragThreshold) this.wasDragged = true;
            if (!this.wasDragged) return;

            this.drag.endPosition = this.getMousePosition(e);
            this.drag.offset = Vector2Math.subtract(this.drag.endPosition, this.drag.startPosition);
            this.draw();
        }
    }

    onMouseUp() {
        if (this.drag.active) {
            this.offset = Vector2Math.add(this.offset, this.drag.offset);
            this.drag = {
                startPosition: new Vector2(),
                endPosition: new Vector2(),
                offset: new Vector2(),
                active: false
            }
            this.draw()
        }
    }

    // Position on the map: the canvas is stretched by CSS, then zoomed and shifted
    getMousePosition(e) {
        const canvasX = e.offsetX * this.canvas.width / this.canvas.clientWidth;
        const canvasY = e.offsetY * this.canvas.height / this.canvas.clientHeight;
        return new Vector2(
            (canvasX / this.zoom.value) - this.offset.x,
            (canvasY / this.zoom.value) - this.offset.y
        );
    }

    getOffset() {
        return Vector2Math.add(this.offset, this.drag.offset);
    }
}