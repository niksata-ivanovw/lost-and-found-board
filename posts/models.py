from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse

from posts.validators import validate_photo_size, validate_not_future


# Create your models here.
class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        abstract = True

class Category(models.Model):
    name = models.CharField(
        max_length=60,
        unique=True
    )
    slug = models.SlugField(
        max_length=70,
        unique=True
    )

    class Meta:
        ordering = ('name',)
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

class Tag(models.Model):
    name = models.CharField(
        max_length=40,
        unique=True
    )

    class Meta:
        ordering = ('name',)

    def save(self, *args, **kwargs):
        self.name = self.name.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Post(TimeStampedModel):
    class Kind(models.TextChoices):
        LOST = 'lost', 'Lost'
        FOUND = 'found', 'Found'

    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        RESOLVED = 'resolved', 'Resolved'
        ARCHIVED = 'archived', 'Archived'
        HIDDEN = 'hidden', 'Hidden'

    kind = models.CharField(
        max_length=10,
        choices=Kind.choices
    )
    title = models.CharField(
        max_length=100,
    )
    description = models.TextField(
        max_length=1500
    )
    photo = models.ImageField(
        upload_to='posts/', blank=True, validators=[validate_photo_size]
    )
    event_date = models.DateField(
        validators=[validate_not_future]
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN,
    )
    reward = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ],
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='posts'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='posts'
    )
    area = models.ForeignKey(
        'locations.Area',
        on_delete=models.PROTECT,
        related_name='posts'
    )
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='posts'
    )

    class Meta:
        ordering = ('-created_at',)
        indexes = [models.Index(fields=['kind', 'status', 'category'], name='post_kind_status_cat_idx')]
        constraints = [
            models.CheckConstraint(
                condition=Q(reward__isnull=True) | Q(kind='lost'),
                name='reward_only_for_lost_posts'
            )
        ]

    def clean(self):
        super().clean()
        if self.reward is not None and self.kind != self.Kind.LOST:
            raise ValidationError({'reward': 'Only lost items can have a reward.'})

    def get_absolute_url(self):
        return reverse('post-detail', kwargs={'pk': self.pk})

    @property
    def is_open(self):
        return self.status == self.Status.OPEN

    def __str__(self):
        return f"{self.get_kind_display()}: {self.title}"

class Report(TimeStampedModel):
    class Reason(models.TextChoices):
        SPAM = 'spam', 'Spam'
        SCAM = 'scam', 'Scam'
        INAPPROPRIATE = 'inappropriate', 'Inappropriate'
        OTHER = 'other', 'Other'

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='reports'
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports'
    )
    reason = models.CharField(
        max_length=20,
        choices=Reason.choices
    )
    comment = models.TextField(
        max_length=500,
        blank=True
    )
    is_handled = models.BooleanField(
        default=False
    )

    class Meta:
        ordering = ('created_at',)
        constraints = [
            models.UniqueConstraint(fields=['post', 'reporter'], name='one_report_per_user_and_post')
        ]

    def __str__(self):
        return f"Report on {self.post_id} by {self.reporter_id}"