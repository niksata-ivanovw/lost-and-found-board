from django.core.mail import send_mail

from django.conf import settings
from django.urls import reverse


def notify_match_owners(match):
    url = settings.SITE_URL + reverse('match-detail', kwargs={'pk': match.pk})
    pairs = (
        (match.lost_post, match.found_post),
        (match.found_post, match.lost_post),
    )
    for mine, other in pairs:
        send_mail(
            subject=f"Possible match for your post: {mine.title}",
            message=(
                f"Hi {mine.owner.username},\n\n"
                f"Your {mine.get_kind_display().lower()} post \"{mine.title}\" may match "
                f"\"{other.title}\" ({match.score}% match).\n"
                f"Review it here: {url}\n"
            ),
            from_email=None,
            recipient_list=[mine.owner.email],
        )

def notify_alert_owner(alert, post):
    url = settings.SITE_URL + post.get_absolute_url()
    send_mail(
        subject=f"New post for your alert \"{alert.name}\"",
        message=(
            f'Hi {alert.owner.username},\n\n'
            f'A new {post.get_kind_display().lower()} post fits your alert: "{post.title}".\n'
            f'See it here: {url}\n'
        ),
        from_email=None,
        recipient_list=[alert.owner.email],
    )
