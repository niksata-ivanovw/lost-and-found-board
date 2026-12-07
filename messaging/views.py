from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import DeleteView, DetailView, ListView, UpdateView
from django.views.generic.edit import FormMixin

from messaging.forms import MessageForm
from messaging.models import Conversation, Message
from messaging.mixins import SenderQuerysetMixin
from posts.models import Post

# Create your views here.
class InboxView(LoginRequiredMixin, ListView):
    template_name = 'messaging/inbox.html'
    context_object_name = 'conversations'
    paginate_by = 15

    def get_queryset(self):
        return Conversation.objects.for_user(self.request.user).select_related('post')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        conversations = list(context['conversations'])
        unread = dict(
            Message.objects.filter(conversation__in=conversations, is_read=False)
            .exclude(sender=self.request.user)
            .order_by()
            .values_list('conversation')
            .annotate(total=Count('pk'))
        )
        for conversation in conversations:
            conversation.other = conversation.other_participant(self.request.user)
            conversation.unread = unread.get(conversation.pk, 0)
        context['conversations'] = conversations
        return context

class ConversationDetailView(LoginRequiredMixin, FormMixin, DetailView):
    template_name = 'messaging/conversation_detail.html'
    context_object_name = 'conversation'
    form_class = MessageForm

    def get_queryset(self):
        return Conversation.objects.for_user(self.request.user).select_related('post')

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        self.object.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)
        return response

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        if form.is_valid():
            return self.form_valid(form)
        return self.form_invalid(form)

    def get_success_url(self):
        return self.object.get_absolute_url()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['chat_messages'] = self.object.messages.select_related('sender')
        context['other'] = self.object.other_participant(self.request.user)
        return context

    def form_valid(self, form):
        message = form.save(commit=False);
        message.conversation = self.object
        message.sender = self.request.user
        message.save()

        Conversation.objects.filter(pk=self.object.pk).update(last_message_at=message.created_at)

        return super().form_valid(form)

class StartConversationView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        post = get_object_or_404(Post.objects.exclude(status=Post.Status.HIDDEN), pk=pk)
        if post.owner_id == request.user.pk:
            messages.error(request, 'This is your own post.')
            return redirect(post)
        conversation = Conversation.objects.start(request.user, post.owner, post=post)
        return redirect(conversation)

class MessageUpdateView(LoginRequiredMixin, SenderQuerysetMixin, SuccessMessageMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = 'messaging/message_form.html'
    success_message = 'Your message was updated.'

    def form_valid(self, form):
        form.instance.edited_at = timezone.now()
        return super().form_valid(form)

    def get_success_url(self):
        return self.object.conversation.get_absolute_url()

class MessageDeleteView(LoginRequiredMixin, SenderQuerysetMixin, SuccessMessageMixin, DeleteView):
    model = Message
    template_name = 'messaging/message_confirm_delete.html'
    success_message = 'Your message was deleted.'

    def get_success_url(self):
        return self.object.conversation.get_absolute_url()