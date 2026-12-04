from django.core.exceptions import ValidationError
from django.utils import timezone

MAX_PHOTO_MB = 3

def validate_not_future(value):
    if value > timezone.localdate():
        raise ValidationError('The date cannot be in the future')

def validate_photo_size(file):
    try:
        size = file.size
    except OSError:
        return
    if size > MAX_PHOTO_MB * 1024 * 1024:
        raise ValidationError(f"The photo must be at most {MAX_PHOTO_MB} MB.")