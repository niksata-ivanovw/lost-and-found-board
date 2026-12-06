import logging
from datetime import timedelta

from celery import shared_task
from django.db.models import Q
from django.utils import timezone

from matches.models import Match, Alert
from matches.notifications import notify_alert_owner, notify_match_owners
from matches.services import MatchScorer
from posts.models import Post

logger = logging.getLogger(__name__)
ARCHIVE_AFTER_DAYS = 30

@shared_task
def find_matches(post_id):
    try:
        post = Post.objects.prefetch_related('tags').get(pk=post_id, status=Post.Status.OPEN)
    except Post.DoesNotExist:
        logger.warning('find_matches: post %s not found or not open', post_id)
        return 0

    other_kind = Post.Kind.FOUND if post.kind == Post.Kind.LOST else Post.Kind.LOST
    candidates = (
        Post.objects.filter(
            kind=other_kind,
            status=Post.Status.OPEN,
            category=post.category,
            area=post.area,
        )
        .exclude(
            owner=post.owner,
        )
        .prefetch_related(
            'tags'
        )
    )

    scorer = MatchScorer()
    created = 0
    for other in candidates:
        lost, found = (post, other) if post.kind == Post.Kind.LOST else (other, post)
        score = scorer.score(lost, found)
        if not scorer.is_match(score):
            continue
        match, was_created = Match.objects.get_or_create(
            lost_post=lost,
            found_post=found,
            defaults={'score': score},
        )
        if was_created:
            created += 1
            notify_match_owners(match)

    logger.info('find_matches: post %s produced %s new matches', post_id, created)
    return created

@shared_task
def notify_alerts(post_id):
    try:
        post = Post.objects.get(pk=post_id, status=Post.Status.OPEN)
    except Post.DoesNotExist:
        return 0

    alerts = (
        Alert.objects.filter(is_active=True, category=post.category)
        .filter(Q(areas=post.area) | Q(areas__isnull=True))
        .exclude(owner=post.owner)
        .select_related('owner')
        .distinct()
    )

    sent = 0
    for alert in alerts:
        if alert.matches_post(post):
            notify_alert_owner(alert, post)
            sent += 1
    return sent

@shared_task
def archive_old_posts():
    limit = timezone.now() - timedelta(days=ARCHIVE_AFTER_DAYS)
    archived = Post.objects.filter(
        status=Post.Status.OPEN,
        created_at__lt=limit,
    ).update(status=Post.Status.ARCHIVED)
    logger.info('archive_old_posts: archived %s posts', archived)
    return archived