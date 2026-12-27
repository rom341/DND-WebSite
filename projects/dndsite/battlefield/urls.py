from django.urls import path

from . import views

urlpatterns = [
    path('battlefield/', views.battlefield, name='battlefield'),
    path('battlefield/select_location/', views.select_location, name='select_location'),
]
