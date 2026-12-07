from django.urls import path

from posts import views

urlpatterns = [
    path('posts/', views.PostListView.as_view(), name='post-list'),
    path('posts/new/', views.PostCreateView.as_view(), name='post-create'),
    path('posts/<int:pk>/', views.PostDetailView.as_view(), name='post-detail'),
    path('posts/<int:pk>/edit/', views.PostUpdateView.as_view(), name='post-edit'),
    path('posts/<int:pk>/delete/', views.PostDeleteView.as_view(), name='post-delete'),
    path('my-posts/', views.MyPostsView.as_view(), name='my-posts'),
    path('posts/<int:pk>/report/', views.ReportCreateView.as_view(), name='report-create'),
    path('moderation/', views.ModerationQueueView.as_view(), name='moderation-queue'),
    path('moderation/reports/<int:pk>/handle/', views.ReportHandleView.as_view(), name='report-handle'),
]