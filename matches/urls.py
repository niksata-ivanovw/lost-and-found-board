from django.urls import path
from matches import views

urlpatterns = [
    path('matches/', views.MyMatchesView.as_view(), name='my-matches'),
    path('matches/<int:pk>/', views.MatchDetailView.as_view(), name='match-detail'),
    path('matches/<int:pk>/decide/', views.MatchDecideView.as_view(), name='match-decide'),
    path('alerts/', views.AlertListView.as_view(), name='alert-list'),
    path('alerts/new/', views.AlertCreateView.as_view(), name='alert-create'),
    path('alerts/<int:pk>/edit/', views.AlertUpdateView.as_view(), name='alert-edit'),
    path('alerts/<int:pk>/delete/', views.AlertDeleteView.as_view(), name='alert-delete'),
    path('moderation/matches/', views.AllMatchesView.as_view(), name='all-matches'),
]