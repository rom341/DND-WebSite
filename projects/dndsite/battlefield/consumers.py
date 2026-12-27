import json
from channels.generic.websocket import WebsocketConsumer
from django.template.loader import render_to_string
from asgiref.sync import async_to_sync
from django.utils.safestring import mark_safe
from service.battle_events import broadcast_location, get_group_name
from service.errors import GameRuleError
from service.placement_services import move_character_by_user
from service.role_services import is_lobby_member

class MoveCharacterConsumer(WebsocketConsumer):
    def connect(self):
        #Initiates once when user connects
        self.user = self.scope["user"]
        self.lobby_id = self.scope['url_route']['kwargs']['current_lobby_id']
        self.chatroom_name = get_group_name(self.lobby_id)

        if not is_lobby_member(self.user, self.lobby_id):
            self.close()
            return

        # Add user to the websocket lobby
        async_to_sync(self.channel_layer.group_add)(
            self.chatroom_name,
            self.channel_name
        )
        
        # Accept the connection
        self.accept()

    def disconnect(self, close_code):
        #Called when the socket closes
        async_to_sync(self.channel_layer.group_discard)(
            self.chatroom_name,
            self.channel_name
        )

    def receive(self, text_data):
        #Called when a message is received from the WebSocket
        # Membership can be revoked while the socket is open
        if not is_lobby_member(self.user, self.lobby_id):
            self.close()
            return

        try:
            data = json.loads(text_data)
            move = {
                'location_id': int(data['current_location_id']),
                'character_id': int(data['name']),
                'row': int(data['row']),
                'column': int(data['column']),
            }
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
            self.send_error("Invalid request")
            return

        try:
            # The lobby comes from the connection, never from the message
            location = move_character_by_user(user=self.user, lobby_id=self.lobby_id, **move)
        except GameRuleError as error:
            self.send_error(str(error))
            return

        broadcast_location(location.id)

    def send_map_update(self, event):
        self.send(text_data=event['message'])

    def send_error(self, message: str):
        message_html = f'<div class="alert alert-danger p-1 small">Error: {message}</div>'
        context: dict[str, any] = {
            "extra_properties": mark_safe('hx-swap-oob="beforeend"'),
            "message": mark_safe(message_html),
        }
        html = render_to_string('notification_container.html', context)
        
        self.send(text_data=html)
