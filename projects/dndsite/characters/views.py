from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required

from core.managers.SessionManager import SessionManager
from characters.forms.ability_forms import SkillForm, SpellForm
from characters.forms.create_character_form import CharacterDetailsForm, EntityBaseForm
from characters.forms.heal_character_form import HealCharacterForm
from characters.forms.uploading_json_files_form import JsonUploadForm
from django.forms.models import model_to_dict
from django.contrib import messages

from service import character_services as chars_service
from service.battle_events import broadcast_location
from service.errors import GameRuleError
    

# Create your views here.
@login_required
def upload_longstory_character_json(request):
    form = JsonUploadForm()
    if request.method == 'POST':
        form = JsonUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                file_content = form.cleaned_data['json_file'].read().decode('utf-8')
                chars_service.import_longstory_character(request.user, file_content)
                return redirect('lobby')
            except GameRuleError as error:
                form.add_error('json_file', str(error))
    return _render_create_character(request, upload_form=form)

@login_required()
def create_character(request):
    if request.method == 'POST':
        entity_base_form = EntityBaseForm(request.POST)
        details_form = CharacterDetailsForm(request.POST)
        for form in (entity_base_form, details_form):
            if not form.is_valid():
                messages.info(request, form.errors.as_text())
                return redirect('create_character')

        chars_service.create_player_character(
            user=request.user,
            entity_base_fields=entity_base_form.cleaned_data,
            character_fields=details_form.get_character_fields(),
            stats=details_form.get_stats(),
            money=details_form.get_money(),
            selected_entity_base_id=details_form.cleaned_data['selected_character_base']
        )
        return redirect('main_page')

    return _render_create_character(request, upload_form=JsonUploadForm())

def _render_create_character(request, upload_form):
    entity_bases = chars_service.get_all_entity_bases()
    return render(request, 'create_character.html', {
        'all_character_templates_list': entity_bases,
        'templates_data_json': {str(entity_base.id): model_to_dict(entity_base) for entity_base in entity_bases},
        'upload_json_files_form': upload_form,
        'entity_base_form': EntityBaseForm()
    })

@login_required
def create_skill(request):
    return _create_ability(request, SkillForm, chars_service.create_skill, 'create_skill.html')

@login_required
def create_spell(request):
    return _create_ability(request, SpellForm, chars_service.create_spell, 'create_spell.html')

def _create_ability(request, form_class, create, template_name):
    if request.method == 'POST':
        form = form_class(request.POST)
        if form.is_valid():
            create(form.cleaned_data)
            return redirect('main_page')
        messages.info(request, form.errors.as_text())
    return render(request, template_name)

@login_required
def my_characters_list(request):
    user = request.user
    all_user_characters = chars_service.get_user_characters(user)
    data = {
        'all_user_characters': all_user_characters
    }
    return render(request, 'my_characters_list.html',data)

@login_required
def heal_character(request):
    if request.method == 'POST':
        session_manager = SessionManager.get_session_manager(request=request)
        current_location = session_manager.get_current_location()
        if not current_location:
            return HttpResponseBadRequest("Location not found.")
        characters_available_for_current_user = chars_service.get_characters_available_for_user_in_location(user=request.user, location=current_location)

        form = HealCharacterForm(request.POST, available_characters=characters_available_for_current_user)
        if form.is_valid():
            character = form.cleaned_data.get('character')
            heal_value = form.cleaned_data.get('health_value')
            heal_type = form.cleaned_data.get('heal_action_type')
            position = chars_service.get_character_position_in_location(character, current_location)
            chars_service.change_health(character_state=position.character_state, heal_value=heal_value, heal_type=heal_type)
            broadcast_location(current_location.id)
            return HttpResponse("Hit points changed")

    return HttpResponseBadRequest("Failed")
