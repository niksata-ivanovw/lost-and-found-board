from django.utils import timezone

from accounts.models import AppUser
from locations.models import Area
from posts.models import Category, Post

PASSWORD = 'Str0ng-pass!23'

def make_user(name='anna', **extra):
    return AppUser.objects.create_user(
        username=name, email=f'{name}@example.com', password=PASSWORD, **extra
    )

def make_post(owner, kind=Post.Kind.LOST, title='Black leather wallet', **extra):
    category, _ = Category.objects.get_or_create(name='Wallets', defaults={'slug': 'wallets'})
    area, _ = Area.objects.get_or_create(name='Druzhba', city='Sofia')
    fields = {
        'description': 'Lost near the metro station',
        'event_date': timezone.localdate(),
        'category': category,
        'area': area,
    }
    fields.update(extra)
    return Post.objects.create(owner=owner, kind=kind, title=title, **fields)
