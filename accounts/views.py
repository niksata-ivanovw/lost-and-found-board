from django.contrib.auth.views import LoginView
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.views.generic import DetailView, UpdateView
from django.urls import reverse_lazy
from django.views.generic.base import TemplateView
from django.views.generic.edit import CreateView

from accounts.forms import RegisterForm, LoginForm, ProfileEditForm
from accounts.models import Profile, AppUser
from posts.models import Post


# Create your views here.
class HomeView(TemplateView):
    template_name = 'home.html'

class RegisterView(SuccessMessageMixin, CreateView):
    form_class = RegisterForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('login')
    success_message = 'Your account has been created. You can log into it now.'

    def form_valid(self, form):
        response = super().form_valid(form)
        group, _ = Group.objects.get_or_create(name='Users')
        self.object.groups.add(group)
        return response

class AppLoginView(LoginView):
    authentication_form = LoginForm
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

class ProfileDetailView(DetailView):
    template_name = 'accounts/profile_detail.html'
    context_object_name = 'profile_user'

    def get_queryset(self):
        return AppUser.objects.select_related('profile')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['open_posts'] = (
            Post.objects.filter(owner=self.object, status=Post.Status.OPEN)
            .select_related('category', 'area')[:12]
        )
        return context

class ProfileEditView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = ProfileEditForm
    template_name = 'accounts/profile_form.html'
    success_message = 'Your profile was updated.'

    def get_object(self, queryset=None):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

    def get_success_url(self):
        return reverse_lazy('profile-detail', kwargs={'pk': self.request.user.pk})