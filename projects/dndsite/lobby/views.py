from django.shortcuts import redirect, render

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponseBadRequest
from core.managers.SessionManager import SessionManager
from lobby.forms.add_character_to_lobby_form import AddCharacterToGroupForm
from lobby.forms.add_npc_to_lobby_form import AddNPCToLobbyForm
from battlefield.utils.contexts.battlefield_context import BattleieldContextContainer
from battlefield.utils.contexts.location_map_context import LocationMapContext
from battlefield.utils.decorators import game_master_required
from service import lobby_services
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

def _render_battle_map(request, lobby, location, form):
    context_container = BattleieldContextContainer(
        current_lobby=lobby,
        location_map_context=LocationMapContext.for_location(location),
        add_character_form=form
    )
    return render(request, 'partials/battle_map.html', context_container.get_context())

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
            return _render_battle_map(request, lobby, location, form)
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
                place_npcs(request.user, form.cleaned_data['entity_base'], form.cleaned_data['count'], lobby, location)
            except GameRuleError as error:
                return HttpResponseBadRequest(str(error))
            return _render_battle_map(request, lobby, location, form)
    return HttpResponseBadRequest("Invalid request.")
