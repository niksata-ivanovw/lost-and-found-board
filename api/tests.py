from datetime import timedelta
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from config.testing import make_post, make_user
from matches.models import Match
from posts.models import Category, Post

# Create your tests here.
class PostApiTests(APITestCase):
    def setUp(self):
        self.anna = make_user('anna')
        self.boris = make_user('boris')
        self.post = make_post(self.anna)

    def payload(self, **overrides):
        data = {
            'kind': 'lost',
            'title': 'Grey backpack',
            'description': 'Left on the tram',
            'event_date': timezone.localdate().isoformat(),
            'category': self.post.category.pk,
            'area': self.post.area.pk,
            'tags': [],
        }
        data.update(overrides)
        return data

    def test_list_is_public_and_paginated(self):
        response = self.client.get(reverse('api-post-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['title'], 'Black leather wallet')

    def test_hidden_and_resolved_posts_are_not_listed(self):
        make_post(self.anna, title='Hidden', status=Post.Status.HIDDEN)
        make_post(self.anna, title='Done', status=Post.Status.RESOLVED)
        response = self.client.get(reverse('api-post-list'))
        self.assertEqual(response.data['count'], 1)

    def test_filters_by_kind_and_category(self):
        keys = Category.objects.create(name='Keys', slug='keys')
        make_post(self.boris, kind=Post.Kind.FOUND, title='Spare keys', category=keys)
        by_kind = self.client.get(reverse('api-post-list'), {'kind': 'found'})
        self.assertEqual([p['title'] for p in by_kind.data['results']], ['Spare keys'])
        by_category = self.client.get(reverse('api-post-list'), {'category': 'wallets'})
        self.assertEqual([p['title'] for p in by_category.data['results']], ['Black leather wallet'])

    def test_bad_area_filter_is_ignored_not_a_crash(self):
        response = self.client.get(reverse('api-post-list'), {'area': 'abc'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_sets_owner_and_queues_matching(self):
        self.client.force_authenticate(self.boris)
        with patch('api.views.run_matching') as run, self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('api-post-list'), self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['owner'], 'boris')
        run.assert_called_once_with(response.data['id'])

    def test_future_date_is_rejected(self):
        self.client.force_authenticate(self.boris)
        future = (timezone.localdate() + timedelta(days=3)).isoformat()
        response = self.client.post(reverse('api-post-list'), self.payload(event_date=future), format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('event_date', response.data)

    def test_reward_on_found_post_is_rejected(self):
        self.client.force_authenticate(self.boris)
        response = self.client.post(
            reverse('api-post-list'), self.payload(kind='found', reward='25.00'), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('reward', response.data)

    def test_only_owner_can_update(self):
        url = reverse('api-post-detail', kwargs={'pk': self.post.pk})
        self.client.force_authenticate(self.boris)
        self.assertEqual(self.client.patch(url, {'title': 'Mine now'}).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.anna)
        response = self.client.patch(url, {'title': 'Brown wallet'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'Brown wallet')

    def test_status_and_kind_cannot_be_changed(self):
        url = reverse('api-post-detail', kwargs={'pk': self.post.pk})
        self.client.force_authenticate(self.anna)
        self.client.patch(url, {'status': 'resolved'})
        self.post.refresh_from_db()
        self.assertEqual(self.post.status, Post.Status.OPEN)
        response = self.client.patch(url, {'kind': 'found'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_owner_can_delete(self):
        url = reverse('api-post-detail', kwargs={'pk': self.post.pk})
        self.client.force_authenticate(self.boris)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.anna)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_hidden_post_is_404(self):
        hidden = make_post(self.anna, title='Hidden', status=Post.Status.HIDDEN)
        response = self.client.get(reverse('api-post-detail', kwargs={'pk': hidden.pk}))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

class MatchApiTests(APITestCase):
    def test_my_matches_needs_login_and_shows_only_own(self):
        anna, boris, carol = make_user('anna'), make_user('boris'), make_user('carol')
        lost = make_post(anna)
        found = make_post(boris, kind=Post.Kind.FOUND)
        Match.objects.create(lost_post=lost, found_post=found, score=80)

        anonymous = self.client.get(reverse('api-my-matches'))
        self.assertIn(anonymous.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

        self.client.force_authenticate(anna)

        self.assertEqual(self.client.get(reverse('api-my-matches')).data['count'], 1)
        self.client.force_authenticate(carol)
        self.assertEqual(self.client.get(reverse('api-my-matches')).data['count'], 0)

    def test_docs_page_is_public(self):
        self.assertEqual(self.client.get(reverse('api-docs')).status_code, 200)