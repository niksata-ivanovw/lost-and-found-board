from django.urls import path

from api import views

urlpatterns = [
    path('', views.ApiDocsView.as_view(), name='api-docs'),
    path('posts/', views.PostListCreateAPIView.as_view(), name='api-post-list'),
    path('posts/<int:pk>/', views.PostDetailAPIView.as_view(), name='api-post-detail'),
    path('my-matches/', views.MyMatchesAPIView.as_view(), name='api-my-matches'),
]