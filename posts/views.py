from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.db import transaction
from matches.tasks import find_matches, notify_alerts
from django.urls import reverse_lazy
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.views.generic.list import ListView

from posts.forms import PostSearchForm, PostCreateForm, PostEditForm
from posts.mixins import OwnerQuerysetMixin
from posts.models import Post


# Create your views here.
class PostListView(ListView):
    model = Post
    template_name = 'posts/post_list.html'
    context_object_name = 'posts'
    paginate_by = 9

    def get_queryset(self):
        queryset = (
            Post.objects.filter(status=Post.Status.OPEN)
            .select_related('category', 'owner', 'area')
            .prefetch_related('tags')
        )
        self.search_form = PostSearchForm(self.request.GET)
        if self.search_form.is_valid():
            queryset = self.search_form.filter_queryset(queryset)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.copy()
        query.pop('page', None)
        context['form'] = self.search_form
        context['querystring'] = query.urlencode()
        return context

class PostDetailView(DetailView):
    model = Post
    template_name = 'posts/post_detail.html'
    context_object_name = 'post'

    def get_queryset(self):
        queryset = Post.objects.select_related('category', 'area', 'owner', 'owner__profile').prefetch_related('tags')
        visible = ~Q(status=Post.Status.HIDDEN)
        if self.request.user.is_authenticated:
            visible |= Q(owner=self.request.user)
        return queryset.filter(visible)

class PostCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Post
    form_class = PostCreateForm
    template_name = 'posts/post_form.html'
    success_message = 'Your post was published'

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        transaction.on_commit(lambda: find_matches.delay(self.object.pk))
        transaction.on_commit(lambda: notify_alerts.delay(self.object.pk))
        return response

class PostUpdateView(LoginRequiredMixin, OwnerQuerysetMixin, SuccessMessageMixin, UpdateView):
    model = Post
    form_class = PostEditForm
    template_name = 'posts/post_form.html'
    success_message = 'Your post was updated'

class PostDeleteView(LoginRequiredMixin, OwnerQuerysetMixin, SuccessMessageMixin, DeleteView):
    model = Post
    template_name = 'posts/post_confirm_delete.html'
    success_url = reverse_lazy('my-posts')
    success_message = 'Your post was deleted.'

class MyPostsView(LoginRequiredMixin, ListView):
    model = Post
    template_name = 'posts/my_posts.html'
    context_object_name = 'posts'
    paginate_by = 10

    def get_queryset(self):
        return Post.objects.filter(owner=self.request.user).select_related('category', 'area')