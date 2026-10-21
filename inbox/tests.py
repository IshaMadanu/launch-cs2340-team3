from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory
from django.utils import timezone

from .context_processors import unread_message_count
from .models import Conversation, Message


class UnreadMessageCountTests(TestCase):
    def setUp(self):
        self.request_factory = RequestFactory()
        self.user_model = get_user_model()
        self.user = self.user_model.objects.create_user(username="recipient")
        self.sender = self.user_model.objects.create_user(username="sender")
        self.other_user = self.user_model.objects.create_user(username="other")
        self.conversation = Conversation.objects.create(
            person_one=self.user,
            person_two=self.sender,
        )
        self.other_conversation = Conversation.objects.create(
            person_one=self.other_user,
            person_two=self.sender,
        )

    def test_counts_unread_messages_received_by_user(self):
        Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="First unread",
        )
        Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="Already read",
            read_at=timezone.now(),
        )
        Message.objects.create(
            conversation=self.conversation,
            sender=self.user,
            body="Sent by recipient",
        )
        Message.objects.create(
            conversation=self.other_conversation,
            sender=self.sender,
            body="For somebody else",
        )

        request = self.request_factory.get("/")
        request.user = self.user

        self.assertEqual(unread_message_count(request), {"unread_message_count": 1})

    def test_anonymous_users_have_no_unread_message_count(self):
        request = self.request_factory.get("/")
        request.user = AnonymousUser()

        self.assertEqual(unread_message_count(request), {"unread_message_count": 0})
