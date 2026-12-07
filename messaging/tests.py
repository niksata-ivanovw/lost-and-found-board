from django.test import TestCase
from django.urls import reverse

from config.testing import make_post, make_user
from messaging.models import Message, Conversation

# Create your tests here.
class ConversationTest(TestCase):
    def setUp(self):
        self.anna, self.boris, self.carol = make_user('anna'), make_user('boris'), make_user('carol')
        self.post = make_post(self.anna)

    def test_contacting_the_owner_creates_one_conversation_and_reuses_it(self):
        self.client.force_login(self.boris)
        url = reverse('conversation-start', kwargs={'pk': self.post.pk})
        response = self.client.post(url)
        conversation = Conversation.objects.get()
        self.assertRedirects(response, conversation.get_absolute_url())
        self.client.post(url)
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(conversation.participants.count(), 2)

    def test_cannot_contact_yourself(self):
        self.client.force_login(self.anna)
        self.client.post(reverse('conversation-start', kwargs={'pk': self.post.pk}))
        self.assertEqual(Conversation.objects.count(), 0)

    def test_outsiders_cannot_open_a_conversation(self):
        conversation = Conversation.objects.start(self.boris, self.anna, post=self.post)
        self.client.force_login(self.carol)

        self.assertEqual(self.client.get(conversation.get_absolute_url()).status_code, 404)

    def test_sending_a_message_saves_it_and_updates_the_time(self):
        conversation = Conversation.objects.start(self.boris, self.anna, post=self.post)
        before = conversation.last_message_at
        self.client.force_login(self.boris)
        response = self.client.post(conversation.get_absolute_url(), {'text': 'Hello there'})
        self.assertRedirects(response, conversation.get_absolute_url())
        message = Message.objects.get()
        self.assertEqual(message.sender, self.boris)
        conversation.refresh_from_db()
        self.assertGreater(conversation.last_message_at, before)

    def test_too_short_message_is_rejected(self):
        conversation = Conversation.objects.start(self.boris, self.anna, post=self.post)
        self.client.force_login(self.boris)
        response = self.client.post(conversation.get_absolute_url(), {'text': 'a'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Message.objects.exists())

    def test_opening_a_conversation_marks_incoming_messages_read(self):
        conversation = Conversation.objects.start(self.boris, self.anna, post=self.post)
        message = Message.objects.create(conversation=conversation, sender=self.anna, text='Hi Boris')
        self.client.force_login(self.boris)

        self.assertContains(self.client.get(reverse('inbox')), '1 new')
        self.client.get(conversation.get_absolute_url())
        message.refresh_from_db()
        self.assertTrue(message.is_read)

    def test_only_the_sender_can_edit_or_delete_a_message(self):
        conversation = Conversation.objects.start(self.boris, self.anna, post=self.post)
        message = Message.objects.create(conversation=conversation, sender=self.anna, text='Original text')
        edit = reverse('message-edit', kwargs={'pk': message.pk})
        delete = reverse('message-delete', kwargs={'pk': message.pk})

        self.client.force_login(self.boris)
        self.assertEqual(self.client.get(edit).status_code, 404)
        self.assertEqual(self.client.post(delete).status_code, 404)
        self.client.force_login(self.anna)
        self.client.post(edit, {'text': 'Changed text'})
        message.refresh_from_db()
        self.assertEqual(message.text, 'Changed text')
        self.assertIsNotNone(message.edited_at)
        self.assertContains(self.client.get(delete), 'Delete this message?')
        self.client.post(delete)
        self.assertFalse(Message.objects.exists())