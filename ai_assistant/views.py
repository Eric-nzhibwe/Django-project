import json
import os
import random
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from .models import Conversation, Message, DestinationKnowledgeBase
from .serializers import ConversationSerializer, MessageSerializer, DestinationKnowledgeBaseSerializer

# Simple response templates
RESPONSES = {
    'greeting': [
        "Hello! How can I assist you with your travel plans today?",
        "Hi there! Ready to plan your next adventure?",
        "Welcome! How can I help you with your travel questions?"
    ],
    'fallback': [
        "I'm here to help with your travel plans. Could you tell me more about what you're looking for?",
        "I'm a travel assistant. I can help you find information about destinations, accommodations, and more.",
        "I'd be happy to help you plan your trip. What would you like to know?"
    ]
}

def get_ai_response(message):
    """Generate a simple response based on the user's message"""
    message = message.lower()
    
    if any(word in message for word in ['hello', 'hi', 'hey', 'greetings']):
        return random.choice(RESPONSES['greeting'])
    
    return random.choice(RESPONSES['fallback'])

class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(user=self.request.user, is_active=True).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        conversation = self.get_object()
        conversation.is_active = False
        conversation.save()
        return Response({'status': 'conversation closed'})

class MessageViewSet(viewsets.ModelViewSet):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(conversation__user=self.request.user)

    def create(self, request, *args, **kwargs):
        # Get conversation ID from request data or create a new one
        conversation_id = request.data.get('conversation')
        if conversation_id:
            conversation = Conversation.objects.get(id=conversation_id, user=request.user)
        else:
            # Create a new conversation
            conversation = Conversation.objects.create(
                user=request.user,
                title=f"New Chat - {request.data.get('content', '')[:30]}..."
            )

        # Save user message
        message = Message.objects.create(
            conversation=conversation,
            message_type='user',
            content=request.data.get('content', ''),
            metadata=request.data.get('metadata', {})
        )

        # Generate simple AI response
        ai_content = get_ai_response(request.data.get('content', ''))
        
        # Save AI response
        ai_message = Message.objects.create(
            conversation=conversation,
            message_type='assistant',
            content=ai_content
        )
        
        # Return both messages
        return Response({
            'user_message': MessageSerializer(message).data,
            'ai_message': MessageSerializer(ai_message).data
        }, status=status.HTTP_201_CREATED)

class DestinationKnowledgeBaseViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DestinationKnowledgeBaseSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = DestinationKnowledgeBase.objects.all()
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        query = request.query_params.get('q', '')
        if not query:
            return Response([])
            
        destinations = DestinationKnowledgeBase.objects.filter(
            models.Q(name__icontains=query) |
            models.Q(description__icontains=query) |
            models.Q(tags__contains=[query])
        )[:10]  # Limit to 10 results
        
        serializer = self.get_serializer(destinations, many=True)
        return Response(serializer.data)

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def generate_itinerary(request):
    """Generate a simple travel itinerary based on user preferences"""
    data = request.data
    destination = data.get('destination', 'Zambia')
    duration = data.get('duration', '1 week')
    travelers = data.get('travelers', 2)
    traveler_type = data.get('traveler_type', 'adults')
    budget = data.get('budget', 'medium')
    interests = ', '.join(data.get('interests', ['sightseeing', 'nature']))
    
    # Create a simple itinerary without AI
    itinerary = f"""Sample Itinerary for {destination}
    
    Duration: {duration}
    Travelers: {travelers} {traveler_type}
    Budget: {budget}
    Interests: {interests}
    
    Day 1: Arrival and Check-in
    - Arrive at your accommodation in {destination}
    - Check-in and get settled
    - Enjoy a welcome dinner at a local restaurant
    
    Day 2: Sightseeing
    - Morning: Visit popular attractions
    - Afternoon: Explore local markets and culture
    - Evening: Relax at your accommodation
    
    Day 3: Activities
    - Full day of activities based on your interests
    - Options include: hiking, wildlife viewing, or cultural experiences
    
    Day 4: Departure
    - Check-out from accommodation
    - Transfer to airport for departure
    
    Note: This is a sample itinerary. Please contact our travel experts for a personalized plan.
    """
    
    return Response({'itinerary': itinerary})
