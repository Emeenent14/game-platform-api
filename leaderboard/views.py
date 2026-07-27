from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.db.models import Max, Count
from .models import Game, Score
from .serializers import (
    GameSerializer, ScoreSubmissionSerializer, LeaderboardEntrySerializer
)


class GameViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /api/games/          — list all active games
    GET /api/games/{slug}/   — game detail
    GET /api/games/{slug}/leaderboard/  — top scores
    """
    queryset = Game.objects.filter(is_active=True)
    serializer_class = GameSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'

    @action(detail=True, methods=['get'], url_path='leaderboard')
    def leaderboard(self, request, slug=None):
        """
        Returns top players for a game, ranked by their best (highest) score.
        Uses aggregation to get each player's best score, then ranks them.

        This is the #1 most likely query to discuss in the interview.
        """
        game = self.get_object()
        limit = min(int(request.query_params.get('limit', 50)), 100)

        # Aggregate: for each player, get their best score and game count
        # This is a single query — no N+1
        leaderboard_qs = (
            Score.objects
            .filter(game=game)
            .values('player__id', 'player__display_name')
            .annotate(
                best_score=Max('value'),
                total_games=Count('id'),
            )
            .order_by('-best_score')[:limit]
        )

        # Add rank numbers
        results = [
            {
                'rank': idx + 1,
                'player_id': entry['player__id'],
                'display_name': entry['player__display_name'],
                'best_score': entry['best_score'],
                'total_games': entry['total_games'],
            }
            for idx, entry in enumerate(leaderboard_qs)
        ]

        serializer = LeaderboardEntrySerializer(results, many=True)
        return Response({
            'game': game.name,
            'total_entries': len(results),
            'leaderboard': serializer.data,
        })


class ScoreSubmissionView(generics.CreateAPIView):
    """
    POST /api/scores/
    Submit a score for an active game.
    """
    serializer_class = ScoreSubmissionSerializer
    permission_classes = [IsAuthenticated]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class PlayerScoreHistoryView(generics.ListAPIView):
    """
    GET /api/scores/me/?game={slug}
    Player's own score history, optionally filtered by game.
    Uses select_related to avoid N+1 on game lookups.
    """
    serializer_class = ScoreSubmissionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Score.objects.filter(
            player=self.request.user
        ).select_related('game')  # <-- Prevents N+1

        game_slug = self.request.query_params.get('game')
        if game_slug:
            qs = qs.filter(game__slug=game_slug)

        return qs
