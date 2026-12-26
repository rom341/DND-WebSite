from django.shortcuts import redirect, render

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponse, HttpResponseBadRequest
from core.managers.SessionManager import SessionManager
from lobby.forms.add_character_to_lobby_form import AddCharacterToGroupForm
from lobby.forms.add_npc_to_lobby_form import AddNPCToLobbyForm
from lobby.forms.remove_character_form import RemoveCharacterForm
from battlefield.utils.decorators import game_master_required
from service import lobby_services, placement_services
from service.battle_events import broadcast_location
from service.character_services import get_characters_in_location
from service.errors import GameRuleError
from service.lookup import find_by_id
from service.placement_services import place_character, place_npcs

# Create your views here.
@login_required
def lobby(request):
    active_user = request.user    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            try:
                selected_lobby = lobby_services.create_lobby_with_gm(active_user, request.POST.get('lobby_name', '').strip())
            except GameRuleError as error:
                messages.error(request, str(error))
                return redirect(reverse('lobby'))
        else:
            selected_lobby = find_by_id(lobby_services.get_lobbys_with_user(active_user), request.POST.get('lobby_id'))

        if selected_lobby is None:
            messages.error(request, "Lobby is not valid")
            return redirect(reverse('lobby'))

        SessionManager.get_session_manager(request=request).set_current_lobby_id(lobby_id=selected_lobby.id)
        return redirect(reverse('battlefield'))

    lobby = lobby_services.get_lobbys_with_user(active_user)   
    data = {
        'lobbys': lobby,
    }

    return render(request, 'lobby.html', data)

@login_required
@game_master_required
def add_character_to_lobby(request):
    if request.method == 'POST':
        lobby = SessionManager.get_session_manager(request=request).get_current_lobby()
        form = AddCharacterToGroupForm(request.POST, lobby=lobby)
        if form.is_valid():
            location = form.cleaned_data['location_id']
            try:
                place_character(
                    character=form.cleaned_data['character_id'],
                    lobby=lobby,
                    location=location,
                    row=form.cleaned_data['target_row'],
                    column=form.cleaned_data['target_column']
                )
            except GameRuleError as error:
                return HttpResponseBadRequest(str(error))
            broadcast_location(location.id)
            return HttpResponse("Character added")
    return HttpResponseBadRequest("Invalid request.")


@login_required
@game_master_required
def add_npc_to_lobby(request):
    if request.method == 'POST':
        lobby = SessionManager.get_session_manager(request=request).get_current_lobby()
        form = AddNPCToLobbyForm(request.POST, lobby=lobby)
        if form.is_valid():
            location = form.cleaned_data['location']
            try:
                place_npcs(request.user, lobby, **form.cleaned_data)
            except GameRuleError as error:
                return HttpResponseBadRequest(str(error))
            broadcast_location(location.id)
            return HttpResponse("NPC added")
        return HttpResponseBadRequest(_get_form_errors(form), content_type='text/plain')
    return HttpResponseBadRequest("Invalid request.")


@login_required
@game_master_required
def remove_character(request):
    if request.method == 'POST':
        session_manager = SessionManager.get_session_manager(request=request)
        lobby = session_manager.get_current_lobby()
        location = session_manager.get_current_location()
        if location is None or location.lobby_id != lobby.id:
            return HttpResponseBadRequest("Location not found.")

        form = RemoveCharacterForm(request.POST, available_characters=get_characters_in_location(location))
        if form.is_valid():
            placement_services.remove_character(form.cleaned_data['character'], location)
            broadcast_location(location.id)
            return HttpResponse("Character removed")
        return HttpResponseBadRequest(_get_form_errors(form), content_type='text/plain')
    return HttpResponseBadRequest("Invalid request.")


def _get_form_errors(form) -> str:
    return "\n".join(
        message if field == '__all__' else f"{form.fields[field].label}: {message}"
        for field, messages_of_field in form.errors.items() for message in messages_of_field
    )
