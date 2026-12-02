from django.contrib.auth.views import LogoutView
from django.urls import path

from accounts.views import HomeView, RegisterView, AppLoginView

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('accounts/register/', RegisterView.as_view(), name='register'),
    path('accounts/login/', AppLoginView.as_view(), name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
]