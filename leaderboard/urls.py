from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'games', views.GameViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('scores/', views.ScoreSubmissionView.as_view(), name='score-submit'),
    path('scores/me/', views.PlayerScoreHistoryView.as_view(), name='score-history'),
]
