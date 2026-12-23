from rest_framework import viewsets, permissions
from drf_spectacular.utils import extend_schema
from .models import Attendance
from .serializers import AttendanceSerializer
from authentication.permissions import IsEnseignantOrStaff


@extend_schema(tags=['Présences & Absences'])
class AttendanceViewSet(viewsets.ModelViewSet):
    """Gestion, enregistrement et consultation des absences et retards (/api/absences)."""
    queryset = Attendance.objects.all().select_related('student__user', 'classroom')
    serializer_class = AttendanceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['student', 'classroom', 'date', 'status']

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.is_authenticated:
            if user.role == 'ELEVE':
                return qs.filter(student__user=user)
            if user.role == 'PARENT':
                return qs.filter(student__parent=user)
        return qs

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsEnseignantOrStaff()]
        return [permissions.IsAuthenticated()]
