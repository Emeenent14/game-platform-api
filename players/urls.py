from django.urls import path
from . import views

urlpatterns = [
    path('players/register/', views.PlayerRegistrationView.as_view(), name='player-register'),
    path('players/me/', views.PlayerProfileView.as_view(), name='player-profile'),
]
