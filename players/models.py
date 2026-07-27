import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser

class Player(AbstractUser):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    display_name = models.CharField(max_length=50, unique=True)
    avatar_url= models.URLField(blank= True, default='')
    is_verified= models.BooleanField(default=False)
    created_at= models.DateTimeField(auto_now_add=True)
    updated_at= models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'players'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.display_name} ({self.email})"