from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class Conversation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now)
    title = models.CharField(max_length=200, default='New Conversation')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username}'s conversation - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

class Message(models.Model):
    MESSAGE_TYPES = [
        ('user', 'User Message'),
        ('assistant', 'Assistant Message'),
        ('system', 'System Message'),
    ]

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES)
    content = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)
    metadata = models.JSONField(default=dict, blank=True)  # For storing additional data like buttons, quick replies, etc.

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.get_message_type_display()}: {self.content[:50]}..."

class DestinationKnowledgeBase(models.Model):
    DESTINATION_TYPES = [
        ('park', 'National Park'),
        ('activity', 'Activity'),
        ('accommodation', 'Accommodation'),
        ('city', 'City'),
        ('region', 'Region'),
    ]

    name = models.CharField(max_length=200)
    destination_type = models.CharField(max_length=20, choices=DESTINATION_TYPES)
    description = models.TextField()
    location = models.CharField(max_length=200, blank=True, null=True)
    best_time_to_visit = models.CharField(max_length=200, blank=True, null=True)
    activities = models.TextField(blank=True, null=True)
    tags = models.JSONField(default=list, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.name} ({self.get_destination_type_display()})"
