from django.db import models
from django.conf import settings

# Create your models here.
class Conversation(models.Model):
    person_one = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="person_one_conversations",
    )

    person_two = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="person_two_conversations",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["person_one", "person_two"],
                name="unique_conversation_thread",
            ),
        ]
    
    def __str__(self):
        return f"{self.person_one} <-> {self.person_two}"
    
    def other_participant(self, user):
        if (user.pk == self.person_two_id):
            return self.person_one
        else:
            return self.person_two
    
class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete = models.CASCADE,
        related_name="sent_messages",
    )

    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender}: {self.body[:40]}"
