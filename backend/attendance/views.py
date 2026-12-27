from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from academics.models import StudentProfile
from authentication.permissions import IsEnseignantOrStaff

from .models import Attendance
from .serializers import AppelSerializer, AttendanceSerializer, LigneAppelSerializer
from .services import classes_autorisees, justification_interdite


@extend_schema(tags=['Présences & Absences'])
class AttendanceViewSet(viewsets.ModelViewSet):
    """Gestion, enregistrement et consultation des absences et retards (/api/absences)."""
    queryset = Attendance.objects.all().select_related('student__user', 'classroom', 'recorded_by')
    serializer_class = AttendanceSerializer
    filterset_fields = ['student', 'classroom', 'date', 'status']

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset().order_by('-date', 'id')
        if user.role == 'ELEVE':
            return qs.filter(student__user=user)
        if user.role == 'PARENT':
            return qs.filter(student__parent=user)
        if user.role == 'ENSEIGNANT':
            return qs.filter(classroom__in=classes_autorisees(user))
        return qs

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        return [IsEnseignantOrStaff()]

    def perform_destroy(self, instance):
        if justification_interdite(self.request.user, instance.status, None):
            raise PermissionDenied("La justification est réservée à l'administration.")
        instance.delete()

    @action(detail=False)
    def classes(self, request):
        return Response(list(classes_autorisees(request.user).values('id', 'name')))

    @action(detail=False, methods=['get', 'put'])
    def appel(self, request):
        """Appel d'une classe entière pour une date (?classroom=1&date=2026-12-27)."""
        params = AppelSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        jour = params.validated_data['date']
        classe = classes_autorisees(request.user).filter(id=params.validated_data['classroom']).first()
        if not classe:
            raise PermissionDenied("Vous n'avez pas accès à cette classe.")
        if jour > timezone.localdate():
            raise ValidationError({'date': 'La date ne peut pas être dans le futur.'})

        eleves = list(
            StudentProfile.objects.filter(current_class=classe)
            .select_related('user')
            .order_by('user__last_name', 'user__first_name', 'id')
        )

        if request.method == 'PUT':
            self._enregistrer(request, classe, jour, {e.id for e in eleves})

        existants = {a.student_id: a for a in Attendance.objects.filter(student__in=eleves, date=jour)}
        lignes = []
        for e in eleves:
            a = existants.get(e.id)
            lignes.append({
                'student': e.id,
                'name': f'{e.user.last_name} {e.user.first_name}',
                'status': a.status if a else 'PRESENT',
                'reason': a.reason if a else '',
                'delay_minutes': a.delay_minutes if a else 0,
                'saved': a is not None,
            })
        return Response(lignes)

    @transaction.atomic
    def _enregistrer(self, request, classe, jour, ids):
        serializer = LigneAppelSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        for ligne in serializer.validated_data:
            eleve = ligne.pop('student')
            if eleve not in ids:
                raise ValidationError({'student': "Un élève n'est pas dans cette classe."})
            if ligne['status'] != 'RETARD':
                ligne['delay_minutes'] = 0

            ancien = Attendance.objects.filter(student_id=eleve, date=jour).first()
            if justification_interdite(request.user, ancien and ancien.status, ligne['status']):
                # Une absence déjà justifiée reste telle quelle
                if ancien and ancien.status == ligne['status']:
                    continue
                raise ValidationError({'status': "La justification est réservée à l'administration."})

            Attendance.objects.update_or_create(
                student_id=eleve,
                date=jour,
                defaults={**ligne, 'classroom': classe, 'recorded_by': request.user},
            )
