import { readErrorMessage } from '../../core/js/api/base.js';

export class APIManager {
    constructor() {
        this.baseBattlefieldUrl = '/battlefield';
    }

    async getLocation(locationId) {
        try {
            const response = await fetch(`/api/location/${locationId}`);
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            return await response.json();
        } catch (error) {
            console.error("Failed to fetch location data:", error);
            return [];
        }
    }
    
    async getLobby(lobbyId) {
        try {
            const response = await fetch(`/api/lobby/${lobbyId}`);
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            return await response.json();
        } catch (error) {
            console.error("Failed to fetch lobby data:", error);
            return [];
        }
    }

    async selectLocation(locationId) {
        const response = await fetch(`${this.baseBattlefieldUrl}/select_location/`, {
            method: "POST",
            body: new URLSearchParams({ location_id: locationId }),
            headers: {
                "X-CSRFToken": document.querySelector('[name=csrfmiddlewaretoken]').value
            }
        });

        if (!response.ok) throw new Error("Cannot open this location");
    }

    async createLocation(data) {
        const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        const response = await fetch(`/api/location/create`, {
            method: "POST",
            body: JSON.stringify(data),
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrftoken
            }
        });

        if (!response.ok) throw new Error(await readErrorMessage(response));
        return await response.json();
    }
}