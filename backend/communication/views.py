from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from drf_spectacular.utils import extend_schema

from .models import Notification
from .serializers import NotificationSerializer
from authentication.permissions import IsAdminOrGestionnaire


@extend_schema(tags=['Notifications & Annonces'])
class NotificationViewSet(viewsets.ModelViewSet):
    """Diffusion et consultation des annonces et notifications (/api/notifications)."""
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['is_read', 'target_role']
    search_fields = ['title', 'message']

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Notification.objects.none()

        if user.role in ['ADMIN', 'GESTIONNAIRE']:
            return Notification.objects.all()

        return Notification.objects.filter(
            Q(recipient=user) | Q(target_role='ALL') | Q(target_role=user.role)
        ).distinct()

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminOrGestionnaire()]
        return [permissions.IsAuthenticated()]

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({'status': 'Notification marquée comme lue'})
