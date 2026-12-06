from django.urls import path

from messaging import views

urlpatterns = [
    path('inbox/', views.InboxView.as_view(), name='inbox'),
    path('conversations/<int:pk>/', views.ConversationDetailView.as_view(), name='conversation-detail'),
    path('posts/<int:pk>/contact/', views.StartConversationView.as_view(), name='conversation-start'),
    path('messages/<int:pk>/edit/', views.MessageUpdateView.as_view(), name='message-edit'),
    path('messages/<int:pk>/delete/', views.MessageDeleteView.as_view(), name='message-delete'),
]