import uuid
from django.db import models
from django.conf import settings

class Game(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length= 100, unique= True)
    slug = models.SlugField(max_length= 100, unique= True)
    description = models.TextField(blank= True, default= '')
    is_active = models.BooleanField(default= True)
    max_score = models.IntegerField(
        null= True, blank= True,
        help_text='Maximum possible score. Null means unlimited'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'game'

    def __str__(self):
        return self.name


class Score(models.Model):
    id = models.UUIDField(
        primary_key= True, 
        default=uuid.uuid4, 
        editable= False)
    player = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete= models.CASCADE,
        related_name='scores'
    )
    game = models.ForeignKey(
        Game,
        on_delete = models.CASCADE,
        related_name= 'scores'
    )
    value = models.BigIntegerField()
    metadata = models.JSONField(
        default=dict, blank=True,
        help_text="Additional context: level, " 
        "difficulty, duration, etc."
    )
    submitted_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        db_table = 'scores'
        ordering = ['-value']
        indexes = [
            models.Index(
                fields=['game', '-value'],
                name='idx_game_score_desc'
            ),
            models.Index(
                fields=['player', 'game'],
                name='idx_player_game'
            ),
            models.Index(
                fields=['-submitted_at'],
                name='idx_submitted_at'
            ),
        ]

    def __str__(self):
        return f"{self.player.display_name}: {self.value} in {self.game.name}"
