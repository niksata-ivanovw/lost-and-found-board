from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError

from django.conf import settings
from posts.models import TimeStampedModel, Post, Category
from django.urls import reverse


# Create your models here.
class MatchQuerySet(models.QuerySet):
    def for_user(self, user):
        return (
            self.filter(Q(lost_post__owner=user) | Q(found_post__owner=user))
            .select_related('lost_post', 'found_post', 'lost_post__owner', 'found_post__owner')
        )

class Match(TimeStampedModel):
    class Status(models.TextChoices):
        SUGGESTED = 'suggested', 'Suggested'
        CONFIRMED = 'confirmed', 'Confirmed'
        REJECTED = 'rejected', 'Rejected'

    lost_post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='matches_as_lost',
    )
    found_post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='matches_as_found',
    )
    score = models.PositiveSmallIntegerField()
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.SUGGESTED,
    )

    objects = MatchQuerySet.as_manager()

    class Meta:
        ordering = ('-score', '-created_at')
        verbose_name_plural = 'matches'
        constraints = [
            models.UniqueConstraint(
                fields=['lost_post', 'found_post'],
                name='unique_match_per_post_pair'
            ),
            models.CheckConstraint(
                condition=Q(score__lte=100),
                name='match_score_at_most_100'
            ),
        ]

    def clean(self):
       super().clean()
       if self.lost_post_id and self.found_post_id:
            if self.lost_post.kind != Post.Kind.LOST:
                raise ValidationError({'lost_post': 'This post is not a lost item.'})
            if self.found_post.kind != Post.Kind.FOUND:
                raise ValidationError({'found_post': 'This post is not a found item.'})
            if self.lost_post.owner_id == self.found_post.owner_id:
                raise ValidationError('You cannot match your own posts with each other.')

    def get_absolute_url(self):
        return reverse('match-detail', kwargs={'pk': self.pk})

    def __str__(self):
        return f"{self.lost_post.title} <-> {self.found_post.title}({self.score}%)"

class Alert(TimeStampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='alerts',
    )
    name = models.CharField(
        max_length=60,
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='alerts',
    )
    areas = models.ManyToManyField(
        'locations.Area',
        blank=True,
        related_name='alerts',
    )
    keywords = models.CharField(
        max_length=200,
        blank=True,
    )
    is_active = models.BooleanField(
        default=True,
    )

    class Meta:
        ordering = ('name',)

    def keyword_list(self):
        return [word.strip().lower() for word in self.keywords.split(',') if word.strip()]

    def matches_post(self, post):
        words = self.keyword_list()
        if not words:
            return True
        text = f"{post.title} {post.description}".lower()
        return any(word in text for word in words)

    def __str__(self):
        return self.name
