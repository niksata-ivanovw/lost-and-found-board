from django.contrib.auth.models import Group
from django.urls import reverse
from django.test import TestCase

from accounts.forms import ProfileEditForm
from accounts.models import AppUser
from config.testing import PASSWORD, make_user

# Create your tests here.
class RegistrationTests(TestCase):
    def register(self, **overrides):
        data = {
            'email': 'new@example.com',
            'username': 'newbie',
            'password1': PASSWORD,
            'password2': PASSWORD,
        }
        data.update(overrides)
        return self.client.post(reverse('register'), data)

    def test_registration_creates_user_profile_and_group(self):
        self.assertRedirects(self.register(), reverse('login'))
        user = AppUser.objects.get(email='new@example.com')
        self.assertTrue(hasattr(user, 'profile'))

        self.assertTrue(user.groups.filter(name='Users').exists())

    def test_duplicate_email_is_rejected_ignoring_case(self):
        make_user('anna')
        response = self.register(email='ANNA@example.com', username='other')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AppUser.objects.count(), 1)

    def test_password_mismatch_is_rejected(self):
        self.assertEqual(self.register(password2='different').status_code, 200)
        self.assertFalse(AppUser.objects.exists())

class LoginTests(TestCase):
    def test_login_with_email(self):
        make_user('anna')
        response = self.client.post(reverse('login'), {'username': 'anna@example.com', 'password': PASSWORD})
        self.assertRedirects(response, reverse('home'))

    def test_wrong_password_shows_a_message(self):
        make_user('anna')
        response = self.client.post(reverse('login'), {'username': 'anna@example.com', 'password': 'nope'})
        self.assertContains(response, 'Wrong email or password')

class ProfileTests(TestCase):
    def test_username_and_email_are_read_only_in_the_edit_form(self):
        form = ProfileEditForm(instance=make_user('anna').profile)
        self.assertTrue(form.fields['username'].disabled)
        self.assertTrue(form.fields['email'].disabled)

    def test_editing_requires_login(self):
        response = self.client.get(reverse('profile-edit'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_user_can_update_their_profile(self):
        user = make_user('anna')
        self.client.force_login(user)
        response = self.client.post(reverse('profile-edit'), {'phone': '+359 888 123 456', 'city': 'Varna', 'bio': ''})
        self.assertRedirects(response, reverse('profile-detail', kwargs={'pk': user.pk}))
        user.profile.refresh_from_db()
        self.assertEqual(user.profile.city, 'Varna')

    def test_is_moderator_property(self):
        user = make_user('mod')
        self.assertFalse(user.is_moderator)

        user.groups.add(Group.objects.create(name='Moderators'))
        self.assertTrue(user.is_moderator)