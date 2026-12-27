from ninja import Router
from ninja.errors import HttpError

from lobby.schemas import AddUserSchema, LobbySchema
from service.account_services import get_user_by_id
from service.battle_events import broadcast_lobby
from service.errors import GameRuleError
from service.lobby_services import add_user_as_player_to_lobby, get_lobby_by_id, get_lobby_with_characters
from service.role_services import is_game_master, is_lobby_member

router = Router()


@router.get("{int:lobby_id}", response=LobbySchema)
def get_lobby(request, lobby_id: int):
    if not is_lobby_member(request.user, lobby_id):
        raise HttpError(403, "You are not a member of this lobby")
    return get_lobby_with_characters(lobby_id)


@router.post("add_user")
def add_user(request, data: AddUserSchema):
    lobby = get_lobby_by_id(data.lobbyId)
    if lobby is None or not is_game_master(request.user, lobby.id):
        raise HttpError(403, "Has no GM role")

    user = get_user_by_id(data.selectedUserId)
    if user is None:
        raise HttpError(404, "User not found")

    try:
        add_user_as_player_to_lobby(user=user, lobby=lobby)
    except GameRuleError as error:
        raise HttpError(400, str(error))

    broadcast_lobby(lobby.id)
