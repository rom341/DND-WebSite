from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from core.managers.SessionManager import SessionManager
from lobby.forms.add_character_to_lobby_form import AddCharacterToGroupForm
from lobby.forms.add_npc_to_lobby_form import AddNPCToLobbyForm
from lobby.forms.remove_character_form import RemoveCharacterForm
from lobby.forms.add_user_to_lobby_form import AddUserToLobbyForm
from battlefield.forms.create_location_form import CreateLocationForm
from battlefield.forms.move_character_form import MoveCharacterForm
from battlefield.utils.contexts.battlefield_context import BattleieldContextContainer
from battlefield.utils.contexts.location_map_context import LocationMapContext
from battlefield.utils.decorators import lobby_id_in_session_required, lobby_membership_required
from characters.forms.heal_character_form import HealCharacterForm
from service import character_services as chars_service
from service.lobby_services import get_users_in_lobby
from service.location_services import get_location_by_id, get_locations_for_lobby, has_user_access_to_location
from service.role_services import is_game_master


# Create your views here.
@login_required
def select_location(request):
    if request.method == 'POST':
        session_manager = SessionManager.get_session_manager(request=request)
        lobby = session_manager.get_current_lobby()
        location = get_location_by_id(location_id=request.POST.get('location_id'))
        if (
            location and lobby
            and location.lobby_id == lobby.id
            and has_user_access_to_location(request.user, location)
        ):
            session_manager.set_current_location_id(location_id=location.id)
            return HttpResponse(status=204)
    return HttpResponseBadRequest("Location not found.")

@login_required
@lobby_id_in_session_required
@lobby_membership_required
def battlefield(request:  HttpRequest):  
    session_manager = SessionManager.get_session_manager(request=request)
    lobby = session_manager.get_current_lobby()
    current_location_id = session_manager.get_current_location_id()
    current_location = session_manager.get_current_location()
    
    # The location in the session may belong to a previously selected lobby
    if current_location is None or current_location.lobby_id != lobby.id:
        current_location_id = None
        current_location = None

    move_character_form = None
    add_character_form = None
    add_npc_form = None
    remove_character_form = None
    add_user_form = None
    heal_character_form = None
    create_location_form = None

    user_is_game_master = is_game_master(request.user, lobby.id)
    if user_is_game_master:
        add_user_form = AddUserToLobbyForm(lobby=lobby)
        create_location_form = CreateLocationForm()

    locations_list = get_locations_for_lobby(lobby)
    if not current_location_id:
        current_location = locations_list.first()
        current_location_id = current_location.id if current_location else None

    if current_location_id and current_location:        
        characters_available_for_current_user = chars_service.get_characters_available_for_user_in_location(user=request.user, location=current_location)

        move_character_form = MoveCharacterForm(available_characters=characters_available_for_current_user)
        heal_character_form = HealCharacterForm(available_characters=characters_available_for_current_user)
        if user_is_game_master:
            add_character_form = AddCharacterToGroupForm(lobby=lobby)
            add_npc_form = AddNPCToLobbyForm(lobby=lobby)
            remove_character_form = RemoveCharacterForm(available_characters=characters_available_for_current_user)
    
    battlefield_context_container = BattleieldContextContainer(
        current_lobby=lobby,
        locations_list=locations_list,
        users_list=get_users_in_lobby(lobby),
        move_character_form=move_character_form,
        add_character_form=add_character_form,
        add_npc_form=add_npc_form,
        add_user_form=add_user_form,
        create_location_form=create_location_form,
        heal_character_form=heal_character_form,
        location_map_context=LocationMapContext.for_location(current_location)
    )
    context = battlefield_context_container.get_context()
    context['is_game_master'] = user_is_game_master
    context['remove_character_form'] = remove_character_form
    session_manager.set_current_location_id(location_id=current_location_id)
    return render(request, 'battlefield.html', context)
    
