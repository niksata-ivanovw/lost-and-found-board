from django.conf import settings
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone

from posts.models import Post, TimeStampedModel


# Create your models here.
class ConversationQuerySet(models.QuerySet):
    def for_user(self, user):
        return self.filter(particippants=user).prefetch_related('participants')

    def between(self, first, second):
        candidates = self.filter(participants=first).filter(participants=second)
        for conversation in candidates:
            if conversation.participants.cound() == 2:
                return conversation
        return None

    def start(self, first, second, post=None):
        with transaction.atomic():
            conversation = self.between(first, second)
            if conversation is None:
                conversation = self.create(post=post)
                conversation.participants.add(first, second)
        return conversation

class Conversation(TimeStampedModel):
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='conversations'
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conversations'
    )
    last_message_at = models.DateTimeField(default=timezone.now)

    objects = ConversationQuerySet.as_manager()

    class Meta:
        ordering = ('-last_message_at',)

    def other_participant(self, user):
        return next((person for person in self.participants.all() if person.pk != user.pk), None)

    def get_absolute_url(self):
        return reverse('conversation-detail', kwargs={'pk': self.pk})

    def __str__(self):
        return f"Conversation: {self.pk}"

class Message(TimeStampedModel):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    text = models.TextField(
        max_length=1000
    )
    edited_at = models.DateTimeField(
        null=True,
        blank=True
    )
    is_read = models.BooleanField(
        default=False
    )

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return f"{self.sender_id}: {self.text[:30]}"