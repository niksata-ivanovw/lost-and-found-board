from django.db import models
from django.utils.text import slugify


# Create your models here.
class Area(models.Model):
    name = models.CharField(
        max_length=80,
    )
    city = models.CharField(
        max_length=80,
        default='Sofia',
    )
    slug = models.SlugField(
        max_length=170,
        blank=True,
        allow_unicode=True,
    )

    class Meta:
        ordering = ['city', 'name']
        constraints = [
            models.UniqueConstraint(fields=['city', 'name'], name='unique_area_per_city')
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.city}--{self.name}", allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name}, {self.city}"
