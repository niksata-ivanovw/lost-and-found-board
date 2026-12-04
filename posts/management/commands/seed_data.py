from django.core.management.base import BaseCommand

from locations.models import Area
from posts.models import Category, Tag

AREAS = [
    'Lozenets', 'Mladost', 'Studentski grad', 'Centre', 'Lyulin', 'Druzhba', 'Nadezhda', 'Vitosha', 'Iztok',
    'Poduyane'
]
CATEGORIES = [
    'Phones', 'Wallets', 'Keys', 'Bags', 'Documents', 'Pets', 'Jewelry', 'Clothing', 'Electronics', 'Other'
]
TAGS = [
    'black', 'white', 'blue', 'red', 'leather', 'small', 'large', 'silver', 'gold', 'damaged'
]

class Command(BaseCommand):
    help = 'Loads sample areas, categories and tags'

    def handle(self, *args, **kwargs):
        for name in AREAS:
            Area.objects.get_or_create(name=name, city='Sofia')
        for name in CATEGORIES:
            Category.objects.get_or_create(name=name, defaults={'slug': name.lower()})
        for name in TAGS:
            Tag.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS('Sample data loaded'))