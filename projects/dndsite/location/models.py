from django.core.exceptions import ValidationError
from django.db import models
from lobby.models import Lobby


# The browser draws every cell, so a huge map freezes the page
MAX_MAP_SIZE = 100

class Location(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    rows_count = models.IntegerField(default=10)
    columns_count = models.IntegerField(default=10)
    lobby = models.ForeignKey(Lobby, on_delete=models.CASCADE, related_name='locations')

    def clean(self):
        """Forms and the admin panel call it; location_services.create_location calls it for the API."""
        for field in ('rows_count', 'columns_count'):
            size = getattr(self, field)
            if isinstance(size, int) and not 1 <= size <= MAX_MAP_SIZE:
                raise ValidationError({field: f"The map size must be from 1 to {MAX_MAP_SIZE}."})

    def __str__(self):
        return f"{self.name} ({self.rows_count}x{self.columns_count})"

