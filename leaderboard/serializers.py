from rest_framework import serializers
from .models import Game, Score


class GameSerializer(serializers.ModelSerializer):
    total_players = serializers.SerializerMethodField()

    class Meta:
        model = Game
        fields = [
            'id', 'name', 'slug', 'description',
            'is_active', 'max_score', 'total_players', 'created_at'
        ]
        read_only_fields = ['id', 'slug', 'created_at']

    def get_total_players(self, obj):
        return obj.scores.values('player').distinct().count()


class ScoreSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = ['id', 'game', 'value', 'metadata', 'submitted_at']
        read_only_fields = ['id', 'submitted_at']

    def validate_value(self, value):
        if value < 0:
            raise serializers.ValidationError("Score cannot be negative.")
        return value

    def validate(self, attrs):
        game = attrs.get('game')
        if game and not game.is_active:
            raise serializers.ValidationError(
                {"game": "Cannot submit scores to an inactive game."}
            )
        if game and game.max_score and attrs['value'] > game.max_score:
            raise serializers.ValidationError(
                {"value": f"Score exceeds maximum of {game.max_score}."}
            )
        return attrs

    def create(self, validated_data):
        # Inject the authenticated player automatically
        validated_data['player'] = self.context['request'].user
        return super().create(validated_data)


class LeaderboardEntrySerializer(serializers.Serializer):
    """
    Read-only serializer for leaderboard entries.
    Not tied to a model — it serializes aggregated query results.
    """
    rank = serializers.IntegerField()
    player_id = serializers.UUIDField()
    display_name = serializers.CharField()
    best_score = serializers.IntegerField()
    total_games = serializers.IntegerField()
