from rest_framework import serializers
from .models import Conversation, Message, DestinationKnowledgeBase

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'message_type', 'content', 'timestamp', 'metadata']
        read_only_fields = ['id', 'timestamp']

class ConversationSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)
    
    class Meta:
        model = Conversation
        fields = ['id', 'title', 'created_at', 'is_active', 'messages']
        read_only_fields = ['id', 'created_at', 'is_active', 'messages']
    
    def create(self, validated_data):
        # Create a new conversation with the current user
        conversation = Conversation.objects.create(
            user=self.context['request'].user,
            **validated_data
        )
        return conversation

class DestinationKnowledgeBaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = DestinationKnowledgeBase
        fields = [
            'id', 'name', 'destination_type', 'description', 
            'location', 'best_time_to_visit', 'activities', 
            'tags', 'metadata'
        ]
        read_only_fields = ['id']

class ItineraryRequestSerializer(serializers.Serializer):
    """Serializer for itinerary generation requests"""
    destination = serializers.CharField(max_length=200, default='Zambia')
    duration = serializers.CharField(max_length=100, default='1 week')
    travelers = serializers.IntegerField(default=2, min_value=1)
    traveler_type = serializers.CharField(max_length=50, default='adults')
    budget = serializers.ChoiceField(
        choices=[('low', 'Low'), ('medium', 'Medium'), ('high', 'High')],
        default='medium'
    )
    interests = serializers.ListField(
        child=serializers.CharField(max_length=100),
        default=['sightseeing', 'nature']
    )
    
    def validate_interests(self, value):
        """Ensure interests is a list of strings"""
        if not isinstance(value, list) or not all(isinstance(i, str) for i in value):
            raise serializers.ValidationError("Interests must be a list of strings.")
        return value
