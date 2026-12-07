from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

# Create your models here.
class AppUser(AbstractUser):
    email = models.EmailField(
        'email address',
        unique=True,
        error_messages={'unique': 'An account with that email address already exists.'},
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    def __str__(self):
        return self.email

    @property
    def is_moderator(self):
        return self.groups.filter(name='Moderators').exists()

class Profile(models.Model):
    phone_validator = RegexValidator(
        regex=r'^\+?[0-9 ]{7,15}$',
        message="Enter a valid phone number, for example +359 888 123 456"
    )
    user = models.OneToOneField(
        AppUser, on_delete=models.CASCADE, related_name='profile'
    )
    phone = models.CharField(
         max_length=20, blank=True, validators=[phone_validator]
    )
    city = models.CharField(
        max_length=60,
        blank=True
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
    )
    bio = models.TextField(
        max_length=500,
        blank=True,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f"Profile of {self.user.email}"