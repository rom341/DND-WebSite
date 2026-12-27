import { apiRequest } from './base.js';

export const LobbyAPI = {
    addUserToLobby: (lobbyId, userId) => apiRequest('/api/lobby/add_user', 'POST', {
        "lobbyId": lobbyId,
        "selectedUserId": userId
    }),
    
    addCharacterToLocation: (characterId, lobbyId, locationId, targetRow, targetColumn) => apiRequest(
        '/api/location/add_character', 
        'POST', 
        {
            "characterId": characterId,
            "lobbyId": lobbyId,
            "locationId": locationId,
            "targetRow": targetRow,
            "targetColumn": targetColumn
        }
    )
};