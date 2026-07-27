from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import get_user_model
from .serializers import PlayerRegistrationSerializer, PlayerProfileSerializer
from wallet.models import Wallet

Player = get_user_model()


class PlayerRegistrationView(generics.CreateAPIView):
    """
    POST /api/players/register/
    Public endpoint — anyone can register.
    """
    serializer_class = PlayerRegistrationSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        player = serializer.save()
        # Auto-create a wallet for every new player
        Wallet.objects.create(player=player)


class PlayerProfileView(generics.RetrieveUpdateAPIView):
    """
    GET/PATCH /api/players/me/
    Players can view and update their own profile.
    """
    serializer_class = PlayerProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        # Always returns the authenticated user's profile
        # No need for a pk in the URL — more secure
        return self.request.user
