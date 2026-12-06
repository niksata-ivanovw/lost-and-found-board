from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.db import transaction
from django.template.base import kwarg_re

from matches.tasks import find_matches, notify_alerts
from django.urls import reverse_lazy
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.views.generic.list import ListView
from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic.edit import CreateView

from posts.forms import PostSearchForm, PostCreateForm, PostEditForm, ReportForm
from posts.mixins import OwnerQuerysetMixin
from posts.models import Post, Report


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

class ReportCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Report
    form_class = ReportForm
    template_name = 'posts/report_form.html'
    success_message = 'Thank you, a moderator will review your report.'

    def dispatch(self, request, *args, **kwargs):
        self.reported_post = get_object_or_404(
            Post.objects.exclude(status=Post.Status.HIDDEN), pk=kwargs['pk']
        )
        if request.user.is_authenticated and self.reported_post.owner_id == request.user.pk:
            messages.error(request, 'You cannot report your own post.')
            return redirect(self.reported_post)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        if Report.objects.filter(post=self.reported_post, reporter=self.request.user).exists():
            form.add_error(None, 'You have already reported this post.')
            return self.form_invalid(self.reported_post)
        form.instance.post = self.reported_post
        form.instance.reported = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return self.reported_post.get_absolute_url()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['reported_post'] = self.reported_post
        return context

class ModerationQueueView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    permission_required = 'posts.view_report'
    raise_exception = True
    template_name = 'posts/moderation_queue.html'
    context_object_name = 'reports'
    paginate_by = 15

    def get_queryset(self):
        return Report.objects.filter(is_handled=False).select_related('post', 'reporter')

class ReportHandleView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = 'post.change_report'
    raise_exception = True
    http_method_names = ['post']

    def post(self, request, pk):
        report = get_object_or_404(Report, pk=pk)
        action = request.POST.get('action')
        if action == 'hide':
            Post.objects.filter(pk=report.post_id).update(status=Post.Status.HIDDEN)
            Report.objects.filter(post_id=report.post_id).update(is_handled=True)
            messages.success(request, 'The report was dismissed.')
        elif action == 'dismiss':
            report.is_handled = True
            report.save(update_fields=['is_handled', 'updated_at'])
            messages.success(request, 'The report was dismissed.')
        else:
            messages.error(request, 'Unknown action.')
        return redirect('moderation-queue')