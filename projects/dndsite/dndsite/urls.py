from django.contrib import admin
from django.urls import include, path

from dndsite.api import api

urlpatterns = [
    path('', include('battlefield.urls')),
    path('', include('accounts.urls')),
    path('', include('characters.urls')),
    path('', include('lobby.urls')),
    path('api/', api.urls),
    path('admin/', admin.site.urls, name='admin'),
]
