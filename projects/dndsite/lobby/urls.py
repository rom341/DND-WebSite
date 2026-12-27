from django.urls import path

from . import views

urlpatterns = [    
    path('lobby/', views.lobby, name='lobby'),
    path('lobby/add_npc_to_lobby/', views.add_npc_to_lobby, name='add_npc_to_lobby'),
    path('lobby/remove_character/', views.remove_character, name='remove_character'),
]
