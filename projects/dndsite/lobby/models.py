from enum import Enum
from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class DefaultRoles(Enum):
    GAME_MASTER = 'GM'
    PLAYER = 'Player'

class Lobby(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class LobbyRole(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

class LobbyMembershipUser(models.Model): 
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='lobby_memberships')
    lobby = models.ForeignKey(Lobby, on_delete=models.CASCADE, related_name='user_memberships')
    role = models.ForeignKey(LobbyRole, on_delete=models.CASCADE, related_name='memberships', null=True, blank=True)

    class Meta:
        unique_together = ('user', 'lobby')
        
    def __str__(self):
        return f"{self.user.username} ({self.role}) in {self.lobby.name}"
