from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError

USER_PERMISSIONS = {
    'posts': [
        'add_post', 'change_post', 'delete_post', 'view_post', 'add_report'
    ],
    'matches': [
        'add_alert', 'change_alert', 'delete_alert', 'view_alert'
    ],
    'messaging': [
        'add_conversation', 'view_conversation', 'add_message', 'change_message', 'delete_message', 'view_message'
    ]
}
MODERATOR_EXTRA_PERMISSIONS = {
    'posts': [
        'add_category', 'change_category', 'view_category', 'add_tag', 'change_tag', 'view_tag', 'view_report', 'change_report'
    ],
    'locations': ['add_area', 'change_area', 'view_area'],
    'matches': ['view_match']
}

class Command(BaseCommand):
    help = 'Creates the Users and Moderators groups with their permissions.'

    def collect(self, mapping):
        permissions = []
        for app_label, codenames in mapping.items():
            found = list(Permission.objects.filter(
                content_type__app_label=app_label, codename__in=codenames
            ))
            if len(found) != len(codenames):
                raise CommandError(f'Missing permissions for "{app_label}". Did you run migrate?')
            permissions.extend(found)
        return permissions

    def handle(self, *args, **options):
        user_permissions = self.collect(USER_PERMISSIONS)
        moderator_permissions = user_permissions + self.collect(MODERATOR_EXTRA_PERMISSIONS)

        users, _ = Group.objects.get_or_create(name='Users')
        moderators, _ = Group.objects.get_or_create(name='Moderators')
        users.permissions.set(user_permissions)
        moderators.permissions.set(moderator_permissions)
        self.stdout.write(self.style.SUCCESS('Groups are ready.'))