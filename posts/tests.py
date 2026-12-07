from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from config.testing import make_post, make_user
from posts.forms import PostEditForm
from posts.models import Post, Report, Tag
from posts.templatetags.post_tags import days_ago

# Create your tests here.
class PostModelTests(TestCase):
    def setUp(self):
        self.owner = make_user('anna')

    def test_new_posts_are_open(self):
        post = make_post(self.owner)
        self.assertEqual(post.status, Post.Status.OPEN)
        self.assertTrue(post.is_open)

    def test_future_date_is_invalid(self):
        post = make_post(self.owner, event_date=timezone.localdate() + timedelta(days=2))
        with self.assertRaises(ValidationError):
            post.full_clean()

    def test_reward_only_for_lost_items(self):
        post = make_post(self.owner)
        post.kind = Post.Kind.FOUND
        post.reward = Decimal('10.00')
        with self.assertRaises(ValidationError):
            post.clean()

    def test_tag_names_are_normalised(self):
        self.assertEqual(Tag.objects.create(name='  Red').name, 'red')

    def test_one_report_per_user_and_post(self):
        reporter = make_user('boris')
        post = make_post(self.owner)
        Report.objects.create(post=post, reporter=reporter, reason='spam')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Report.objects.create(post=post, reporter=reporter, reason='scam')

class PostViewTests(TestCase):
    def setUp(self):
        self.owner, self.other = make_user('anna'), make_user('boris')
        self.post = make_post(self.owner)

    def test_list_is_public_and_shows_only_open_posts(self):
        make_post(self.owner, title='Hidden thing', status=Post.Status.HIDDEN)
        response = self.client.get(reverse('post-list'))
        self.assertContains(response, 'Black leather wallet')
        self.assertNotContains(response, 'Hidden thing')

    def test_create_requires_login(self):
        response = self.client.get(reverse('post-create'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('post-create')}")

    def test_create_sets_owner_and_queues_matching(self):
        self.client.force_login(self.owner)
        data = {
            'kind': 'found',
            'title': 'Found keys',
            'description': 'Keys on a bench',
            'event_date': timezone.localdate().isoformat(),
            'category': self.post.category.pk,
            'area': self.post.area.pk
        }
        with patch('posts.views.run_matching') as run, self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('post-create'), data)
        created = Post.objects.get(title='Found keys')
        self.assertRedirects(response, created.get_absolute_url())
        self.assertEqual(created.owner, self.owner)
        run.assert_called_once_with(created.pk)

    def test_future_date_shows_an_error(self):
        self.client.force_login(self.owner)
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        data = {
            'kind': 'lost',
            'title': 'Umbrella',
            'description': 'Red one',
            'event_date': tomorrow,
            'category': self.post.category.pk,
            'area': self.post.area.pk
        }
        response = self.client.post(reverse('post-create'), data)
        self.assertContains(response, 'cannot be in the future')
        self.assertFalse(Post.objects.filter(title='Umbrella').exists())

    def test_other_users_cannot_edit_or_delete(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('post-edit', kwargs={'pk': self.post.pk})).status_code, 404)
        self.assertEqual(self.client.post(reverse('post-delete', kwargs={'pk': self.post.pk})).status_code, 404)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_edit_form_disables_the_kind_fields(self):
        self.assertTrue(PostEditForm(instance=self.post).fields['kind'].disabled)

    def test_delete_asks_for_confirmation_first(self):
        self.client.force_login(self.owner)
        url = reverse('post-delete', kwargs={'pk': self.post.pk})
        self.assertContains(self.client.get(url), 'Delete this post?')

        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

        self.assertRedirects(self.client.post(url), reverse('my-posts'))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_hidden_post_is_visible_only_to_its_owner(self):
        hidden = make_post(self.owner, title='Hidden', status=Post.Status.HIDDEN)
        url = reverse('post-detail', kwargs={'pk': hidden.pk})
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_my_posts_requires_login(self):
        self.assertEqual(self.client.get(reverse('my-posts')).status_code, 302)

class PostSearchTests(TestCase):
    def setUp(self):
        owner = make_user('anna')
        make_post(owner, title='Red umbrella')
        make_post(owner, kind=Post.Kind.FOUND, title='Blue bag')

    def test_filter_by_kind(self):
        response = self.client.get(reverse('post-list'), {'kind': 'found'})
        self.assertContains(response, 'Blue bag')
        self.assertNotContains(response, 'Red umbrella')

    def test_search_by_keyword(self):
        response = self.client.get(reverse('post-list'), {'q': 'umbrella'})
        self.assertContains(response, 'Red umbrella')
        self.assertNotContains(response, 'Blue bag')

    def test_sort_by_title(self):
        response = self.client.get(reverse('post-list'), {'sort': 'title'})
        self.assertEqual([p.title for p in response.context['posts']], ['Blue bag', 'Red umbrella'])

class TemplateFilterTests(TestCase):
    def test_days_ago(self):
        today = timezone.localdate()
        self.assertEqual(days_ago(today), 'today')
        self.assertEqual(days_ago(today - timedelta(days=1)), 'yesterday')
        self.assertEqual(days_ago(today - timedelta(days=3)), '3 days ago')
        self.assertEqual(days_ago(None), '')

class ReportAndModerationTests(TestCase):
    def setUp(self):
        call_command('setup_groups')
        self.owner, self.reporter = make_user('anna'), make_user('boris')
        self.post = make_post(self.owner)
        self.moderator = make_user('mod')

        self.moderator.groups.add(Group.objects.get(name='Moderators'))

    def test_report_flow_and_duplicate_protection(self):
        self.client.force_login(self.reporter)
        url = reverse('report-create', kwargs={'pk': self.post.pk})
        self.assertRedirects(self.client.post(url, {'reason': 'spam', 'comment': ''}),
                             self.post.get_absolute_url())
        self.assertEqual(Report.objects.count(), 1)
        response = self.client.post(url, {'reason': 'spam', 'comment': ''})
        self.assertContains(response, 'already reported')
        self.assertEqual(Report.objects.count(), 1)

    def test_owner_cannot_report_own_post(self):
        self.client.force_login(self.owner)
        self.client.post(reverse('report-create', kwargs={'pk': self.post.pk}), {'reason': 'spam'})
        self.assertFalse(Report.objects.exists())

    def test_other_reason_needs_details(self):
        self.client.force_login(self.reporter)
        response = self.client.post(
            reverse('report-create', kwargs={'pk': self.post.pk}), {'reason': 'other', 'comment': ''}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Report.objects.exists())

    def test_normal_users_cannot_open_the_moderation_queue(self):
        self.client.force_login(self.reporter)
        self.assertEqual(self.client.get(reverse('moderation-queue')).status_code, 403)

    def test_moderator_can_hide_a_reported_post(self):
        report = Report.objects.create(post=self.post, reporter=self.reporter, reason='scam')
        self.client.force_login(self.moderator)

        self.assertEqual(self.client.get(reverse('moderation-queue')).status_code, 200)
        self.client.post(reverse('report-handle', kwargs={'pk': report.pk}), {'action': 'hide'})
        self.post.refresh_from_db()
        report.refresh_from_db()
        self.assertEqual(self.post.status, Post.Status.HIDDEN)
        self.assertTrue(report.is_handled)