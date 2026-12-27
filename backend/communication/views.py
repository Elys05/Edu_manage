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
    filterset_fields = ['target_role']
    search_fields = ['title', 'message']

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Notification.objects.none()
        if user.role in ['ADMIN', 'GESTIONNAIRE']:
            return Notification.objects.all().order_by('-created_at', '-id')
        return self._destinees(user).order_by('-created_at', '-id')

    def _destinees(self, user):
        # Un message adressé à une personne précise n'est visible que par elle
        return Notification.objects.filter(
            Q(recipient=user) | Q(recipient__isnull=True, target_role__in=['ALL', user.role])
        )

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminOrGestionnaire()]
        return [permissions.IsAuthenticated()]

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        self.get_object().read_by.add(request.user)
        return Response({'status': 'Notification marquée comme lue'})

    @action(detail=False)
    def unread_count(self, request):
        non_lues = self._destinees(request.user).exclude(read_by=request.user).exclude(sender=request.user)
        return Response({'count': non_lues.count()})
