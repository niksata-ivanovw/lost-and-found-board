from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.contrib.auth.mixins import PermissionRequiredMixin

from matches.forms import AlertForm, MatchStatusForm
from matches.models import Match, Alert
from posts.mixins import OwnerQuerysetMixin
from posts.models import Post

class MyMatchesView(LoginRequiredMixin, ListView):
    template_name = 'matches/my_matches.html'
    context_object_name = 'matches'
    paginate_by = 10

    def get_queryset(self):
        return Match.objects.for_user(self.request.user)

class MatchDetailView(LoginRequiredMixin, DetailView):
    template_name = 'matches/match_detail.html'
    context_object_name = 'match'

    def get_queryset(self):
        return Match.objects.for_user(self.request.user)

class MatchDecideView(LoginRequiredMixin, UpdateView):
    form_class = MatchStatusForm
    http_method_names = ['post']

    def get_queryset(self):
        return Match.objects.for_user(self.request.user)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.status != Match.Status.SUGGESTED:
            messages.error(request, 'This match was already reviewed.')
            return redirect(self.object)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            if self.object.status == Match.Status.CONFIRMED:
                post_ids = [self.object.lost_post_id, self.object.found_post_id]
                Post.objects.filter(pk__in=post_ids).update(status=Post.Status.RESOLVED)
                Match.objects.filter(
                    Q(lost_post_id__in=post_ids) | Q(found_post_id__in=post_ids),
                    status=Match.Status.SUGGESTED
                ).exclude(pk=self.object.pk).update(status=Match.Status.REJECTED)
        messages.success(self.request, 'Thanks, your answer was saved.')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Please confirm or reject the match.')
        return redirect(self.object)

class AlertListView(LoginRequiredMixin, ListView):
    template_name = 'matches/alert_list.html'
    context_object_name = 'alerts'

    def get_queryset(self):
        return (
            Alert.objects.filter(owner=self.request.user)
            .select_related('category')
            .prefetch_related('areas')
        )

class AlertCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Alert
    form_class = AlertForm
    template_name = 'matches/alert_form.html'
    success_url = reverse_lazy('alert-list')
    success_message = 'Your alert was created.'

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

class AlertUpdateView(LoginRequiredMixin, OwnerQuerysetMixin, SuccessMessageMixin, UpdateView):
    model = Alert
    form_class = AlertForm
    template_name = 'matches/alert_form.html'
    success_url = reverse_lazy('alert-list')
    success_message = 'Your alert was updated.'

class AlertDeleteView(LoginRequiredMixin, OwnerQuerysetMixin, SuccessMessageMixin, DeleteView):
    model = Alert
    template_name = 'matches/alert_confirm_delete.html'
    success_url = reverse_lazy('alert-list')
    success_message = 'Your alert was deleted.'

class AllMatchesView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    permission_required = 'matches.view_match'
    raise_exception = True
    template_name = 'matches/all_matches.html'
    context_object_name = 'matches'
    paginate_by = 20

    def get_queryset(self):
        return Match.objects.select_related(
            'lost_post', 'found_post', 'lost_post__owner', 'found_post__owner'
        )