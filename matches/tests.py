from datetime import timedelta
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from config.testing import make_post, make_user
from matches.dispatch import run_matching
from matches.models import Alert, Match
from matches.services import DateProximityRule, MatchScorer, SharedTagsRule, TitleWordsRule
from matches.tasks import archive_old_posts, find_matches, notify_alerts
from posts.models import Category, Post, Tag

class ScoringRuleTests(TestCase):
    def setUp(self):
        self.anna, self.boris = make_user('anna'), make_user('boris')

    def test_shared_tags_give_points_per_tag(self):
        lost, found = make_post(self.anna), make_post(self.boris, kind=Post.Kind.FOUND)
        black, leather = Tag.objects.create(name='black'), Tag.objects.create(name='leather')
        lost.tags.add(black, leather)
        found.tags.add(black, leather)
        self.assertEqual(SharedTagsRule().score(lost, found), 30)

    def test_title_words_overlap(self):
        lost = make_post(self.anna, title='Black leather wallet')
        same = make_post(self.boris, kind=Post.Kind.FOUND, title='Wallet black leather')
        other = make_post(self.boris, kind=Post.Kind.FOUND, title='Red umbrella')
        self.assertEqual(TitleWordsRule().score(lost, same), 30)
        self.assertEqual(TitleWordsRule().score(lost, other), 0)

    def test_date_proximity_steps(self):
        today = timezone.localdate()
        lost = make_post(self.anna, event_date=today)
        points = {}
        for days in (0, 2, 5, 20):
            found = make_post(self.boris, kind=Post.Kind.FOUND, event_date=today - timedelta(days=days))
            points[days] = DateProximityRule().score(lost, found)
        self.assertEqual(points, {0: 30, 2: 20, 5:10, 20: 0})

    def test_scorer_threshold(self):
        scorer = MatchScorer()
        lost = make_post(self.anna)
        good = make_post(self.boris, kind=Post.Kind.FOUND, title='Black leather wallet')
        bad = make_post(
            self.boris, kind=Post.Kind.FOUND, title='Red umbrella', event_date=timezone.localdate() - timedelta(days=20),
        )
        self.assertTrue(scorer.is_match(scorer.score(lost, good)))
        self.assertFalse(scorer.is_match(scorer.score(lost, bad)))

class MatchModelTests(TestCase):
    def setUp(self):
        self.anna, self.boris = make_user('anna'), make_user('boris')
        self.lost = make_post(self.anna)
        self.found = make_post(self.boris, kind=Post.Kind.FOUND)

    def test_cannot_match_own_posts(self):
        own_found = make_post(self.anna, kind=Post.Kind.FOUND)
        with self.assertRaises(ValidationError):
            Match(lost_post=self.lost, found_post=own_found, score=50).clean()

    def test_lost_and_found_roles_are_checked(self):
        with self.assertRaises(ValidationError):
            Match(lost_post=self.found, found_post=self.lost, score=50).clean()

    def test_score_cannot_exceed_100(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Match.objects.create(lost_post=self.lost, found_post=self.found, score=101)

    def test_pair_is_unique(self):
        Match.objects.create(lost_post=self.lost, found_post=self.found, score=70)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Match.objects.create(lost_post=self.lost, found_post=self.found, score=70)

class TaskTests(TestCase):
    def setUp(self):
        self.anna, self.boris = make_user('anna'), make_user('boris')
        self.lost = make_post(self.anna)
        self.found = make_post(self.boris, kind=Post.Kind.FOUND, title='Black leather wallet found')

    def test_find_matches_creates_a_match_and_notifies(self):
        with patch('matches.tasks.notify_match_owners') as notify:
            created = find_matches(self.found.pk)
        self.assertEqual(created, 1)
        match = Match.objects.get()
        self.assertEqual((match.lost_post, match.found_post), (self.lost, self.found))
        notify.assert_called_once_with(match)

    def test_running_twice_does_not_duplicate(self):
        with patch('matches.tasks.notify_match_owners'):
            find_matches(self.found.pk)
            self.assertEqual(find_matches(self.found.pk), 0)
        self.assertEqual(Match.objects.count(), 1)

    def test_same_owner_is_never_matched(self):
        mine = make_post(self.anna, kind=Post.Kind.FOUND, title='Black leather wallet')
        with patch('matches.tasks.notify_match_owners'):
            self.assertEqual(find_matches(mine.pk), 0)

    def test_other_category_is_not_matched(self):
        keys = Category.objects.create(name='Keys', slug='keys')
        other = make_post(self.boris, kind=Post.Kind.FOUND, title='Black leather wallet', category=keys)
        with patch('matches.tasks.notify_match_owners'):
            self.assertEqual(find_matches(other.pk), 0)

    def test_closed_post_is_skipped(self):
        Post.objects.filter(pk=self.found.pk).update(status=Post.Status.RESOLVED)
        self.assertEqual(find_matches(self.found.pk), 0)

    def test_alert_keywords(self):
        alert = Alert.objects.create(
            owner=self.boris, name='Wallets', category=self.lost.category, keywords='Wallet, keys'
        )
        self.assertTrue(alert.matches_post(self.lost))
        alert.keywords = 'umbrella'
        self.assertFalse(alert.matches_post(self.lost))
        alert.keywords = ''
        self.assertTrue(alert.matches_post(self.lost))

    def test_notify_alerts_skips_the_post_owner(self):
        Alert.objects.create(owner=self.boris, name='Boris', category=self.lost.category)
        with patch('matches.tasks.notify_alert_owner') as notify:
            sent = notify_alerts(self.lost.pk)
        self.assertEqual(sent, 1)
        self.assertEqual(notify.call_args.args[0].owner, self.boris)

    def test_archive_old_posts(self):
        Post.objects.filter(pk=self.lost.pk).update(created_at=timezone.now() - timedelta(days=40))
        self.assertEqual(archive_old_posts(), 1)
        self.lost.refresh_from_db()
        self.found.refresh_from_db()
        self.assertEqual(self.lost.status, Post.Status.ARCHIVED)
        self.assertEqual(self.found.status, Post.Status.OPEN)

    def test_run_matching_survives_a_broker_error(self):
        with patch('matches.dispatch.find_matches') as find, patch('matches.dispatch.notify_alerts') as alerts:
            find.delay.side_effect = ConnectionResetError('redis is down')
            run_matching(1)
        alerts.delay.assert_called_once_with(1)

class MatchViewTests(TestCase):
    def setUp(self):
        self.anna, self.boris, self.carol = make_user('anna'), make_user('boris'), make_user('carol')
        self.lost = make_post(self.anna)
        self.found = make_post(self.boris, kind=Post.Kind.FOUND)
        self.match = Match.objects.create(lost_post=self.lost, found_post=self.found, score=80)

    def test_outsiders_see_nothing(self):
        self.client.force_login(self.carol)
        self.assertEqual(len(self.client.get(reverse('my-matches')).context['matches']), 0)
        self.assertEqual(self.client.get(self.match.get_absolute_url()).status_code, 404)

    def test_confirm_resolves_both_posts_and_only_once(self):
        self.client.force_login(self.boris)
        url = reverse('match-decide', kwargs={'pk': self.match.pk})
        response = self.client.post(url, {'status': 'confirmed'})
        self.assertRedirects(response, self.match.get_absolute_url())
        for item in (self.match, self.lost, self.found):
            item.refresh_from_db()
        self.assertEqual(self.match.status, Match.Status.CONFIRMED)
        self.assertEqual(self.lost.status, Post.Status.RESOLVED)
        self.assertEqual(self.found.status, Post.Status.RESOLVED)
        self.client.post(url, {'status': 'rejected'})
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, Match.Status.CONFIRMED)

    def test_invalid_status_is_ignored(self):
        self.client.force_login(self.boris)
        self.client.post(reverse('match-decide', kwargs={'pk': self.match.pk}), {'status': 'suggested'})
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, Match.Status.SUGGESTED)

    def test_alert_crud_is_owner_only(self):
        self.client.force_login(self.anna)
        data = {'name': 'Wallets', 'category': self.lost.category.pk, 'keywords': 'Wallet', 'is_active': 'on'}
        response = self.client.post(reverse('alert-create'), data)
        self.assertRedirects(response, reverse('alert-list'))
        alert = Alert.objects.get()
        self.assertEqual(alert.owner, self.anna)
        self.assertEqual(alert.keywords, 'wallet')
        self.client.force_login(self.boris)
        self.assertEqual(self.client.get(reverse('alert-edit', kwargs={'pk': alert.pk})).status_code, 404)
        self.assertEqual(self.client.post(reverse('alert-delete', kwargs={'pk': alert.pk})).status_code, 404)

    def test_alert_delete_asks_first(self):
        alert = Alert.objects.create(owner=self.anna, name='Wallets', category=self.lost.category)
        self.client.force_login(self.anna)
        url = reverse('alert-delete', kwargs={'pk': alert.pk})
        self.assertContains(self.client.get(url), 'Delete this alert?')
        self.client.post(url)
        self.assertFalse(Alert.objects.exists())