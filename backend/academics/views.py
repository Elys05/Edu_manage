from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from django.db import transaction

from .models import Classroom, Subject, TeacherProfile, StudentProfile, Timetable, Evaluation, Grade, ReportCard
from .serializers import (
    ClassroomSerializer,
    SubjectSerializer,
    TeacherProfileSerializer,
    TeacherCreateSerializer,
    StudentProfileSerializer,
    StudentCreateSerializer,
    TimetableSerializer,
    EvaluationSerializer,
    GradeSerializer,
    ReportCardSerializer,
    SaisieNoteSerializer
)
from core.mixins import SuppressionProtegee
from authentication.permissions import ReadOnlyOrStaff, IsEnseignantOrStaff, IsAdminOrGestionnaire
from .services import moyenne_generale, moyennes_par_matiere, affectations, arrondi, mention

@extend_schema(tags=['Pédagogie - Classes'])
class ClassroomViewSet(SuppressionProtegee, viewsets.ModelViewSet):
    """Gestion des classes et de leurs effectifs (/api/classes)."""
    dependances = {
        'students': 'élèves', 'evaluations': 'évaluations', 'timetables': 'créneaux',
        'attendances': 'présences', 'report_cards': 'bulletins',
    }
    queryset = Classroom.objects.all().select_related('school_year', 'main_teacher')
    serializer_class = ClassroomSerializer
    permission_classes = [ReadOnlyOrStaff]
    filterset_fields = ['level', 'school_year']
    search_fields = ['name']


@extend_schema(tags=['Pédagogie - Matières'])
class SubjectViewSet(SuppressionProtegee, viewsets.ModelViewSet):
    """Gestion des matières enseignées (/api/matieres)."""
    dependances = {'evaluations': 'évaluations', 'timetables': 'créneaux'}
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [ReadOnlyOrStaff]
    search_fields = ['name', 'code']


@extend_schema(tags=['Enseignants'])
class TeacherViewSet(SuppressionProtegee, viewsets.ModelViewSet):
    """Gestion des enseignants (/api/enseignants)."""
    dependances = {'evaluations': 'évaluations', 'timetables': 'créneaux'}
    queryset = TeacherProfile.objects.all().select_related('user').prefetch_related('subjects').order_by(
        'user__last_name', 'user__first_name', 'id'
    )
    serializer_class = TeacherProfileSerializer
    permission_classes = [ReadOnlyOrStaff]
    filterset_fields = ['speciality']
    search_fields = ['matricule', 'user__first_name', 'user__last_name', 'user__email']

    def perform_destroy(self, instance):
        instance.user.delete()  # supprime la fiche et son compte

    def create(self, request, *args, **kwargs):
        serializer = TeacherCreateSerializer(data=request.data)
        if serializer.is_valid():
            teacher = serializer.save()
            return Response(TeacherProfileSerializer(teacher).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['Élèves'])
class StudentViewSet(SuppressionProtegee, viewsets.ModelViewSet):
    """Gestion des élèves et inscriptions (/api/eleves)."""
    dependances = {'grades': 'notes', 'attendances': 'présences', 'report_cards': 'bulletins'}
    queryset = StudentProfile.objects.all().select_related('user', 'current_class', 'parent').order_by('user__last_name', 'user__first_name', 'id')
    serializer_class = StudentProfileSerializer
    permission_classes = [ReadOnlyOrStaff]
    filterset_fields = ['current_class', 'blood_group']
    search_fields = ['matricule', 'user__first_name', 'user__last_name', 'user__email']

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.is_authenticated:
            if user.role == 'ELEVE':
                return qs.filter(user=user)
            if user.role == 'PARENT':
                return qs.filter(parent=user)
        return qs

    def perform_destroy(self, instance):
        instance.user.delete()  # supprime la fiche et son compte

    def create(self, request, *args, **kwargs):
        serializer = StudentCreateSerializer(data=request.data)
        if serializer.is_valid():
            student = serializer.save()
            return Response(StudentProfileSerializer(student).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['Emplois du temps'])
class TimetableViewSet(viewsets.ModelViewSet):
    """Gestion des emplois du temps (/api/emplois-du-temps)."""
    queryset = Timetable.objects.all().select_related('classroom', 'subject', 'teacher__user')
    serializer_class = TimetableSerializer
    permission_classes = [ReadOnlyOrStaff]
    filterset_fields = ['classroom', 'day_of_week', 'teacher']

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset().order_by('start_time', 'id')
        if user.role == 'ELEVE':
            return qs.filter(classroom__students__user=user)
        if user.role == 'PARENT':
            return qs.filter(classroom__students__parent=user).distinct()
        if user.role == 'ENSEIGNANT':
            return qs.filter(teacher__user=user)
        return qs


@extend_schema(tags=['Évaluations'])
class EvaluationViewSet(viewsets.ModelViewSet):
    """Gestion des devoirs, examens et interrogations."""
    queryset = Evaluation.objects.all().select_related('classroom', 'subject', 'teacher__user')
    serializer_class = EvaluationSerializer
    permission_classes = [IsEnseignantOrStaff]
    filterset_fields = ['classroom', 'subject', 'period', 'evaluation_type']

    def get_queryset(self):
        qs = super().get_queryset().order_by('-date', '-id')
        if self.request.user.role == 'ENSEIGNANT':
            return qs.filter(teacher__user=self.request.user)
        return qs

    @action(detail=False)
    def affectations(self, request):
        """Classes et matières de l'enseignant connecté."""
        profil = getattr(request.user, 'teacher_profile', None)
        return Response([
            {'classroom': c.id, 'classroom_name': c.name, 'subject': m.id, 'subject_name': m.name}
            for c, m in (affectations(profil) if profil else [])
        ])

    @action(detail=True, methods=['get', 'put'])
    def notes(self, request, pk=None):
        """Lecture et saisie des notes de toute la classe."""
        evaluation = self.get_object()
        eleves = StudentProfile.objects.filter(current_class=evaluation.classroom).select_related('user')
        eleves = eleves.order_by('user__last_name', 'user__first_name', 'id')

        if request.method == 'PUT':
            serializer = SaisieNoteSerializer(data=request.data, many=True)
            serializer.is_valid(raise_exception=True)
            ids = {e.id for e in eleves}
            for ligne in serializer.validated_data:
                score = ligne['score']
                if ligne['student'] not in ids:
                    return Response({'detail': "Un élève n'est pas dans cette classe."}, status=400)
                if score is not None and not 0 <= score <= evaluation.max_score:
                    return Response(
                        {'detail': f'Les notes doivent être comprises entre 0 et {evaluation.max_score}.'},
                        status=400,
                    )
            with transaction.atomic():
                for ligne in serializer.validated_data:
                    cle = {'evaluation': evaluation, 'student_id': ligne['student']}
                    if ligne['score'] is None:
                        Grade.objects.filter(**cle).delete()
                    else:
                        Grade.objects.update_or_create(
                            **cle,
                            defaults={'score': ligne['score'], 'comment': ligne.get('comment', '')},
                        )

        existantes = {g.student_id: g for g in evaluation.grades.all()}
        return Response([
            {
                'student': e.id,
                'matricule': e.matricule,
                'name': f'{e.user.last_name} {e.user.first_name}',
                'score': existantes[e.id].score if e.id in existantes else None,
                'comment': existantes[e.id].comment if e.id in existantes else '',
            }
            for e in eleves
        ])


@extend_schema(tags=['Notes'])
class GradeViewSet(viewsets.ModelViewSet):
    """Gestion et saisie des notes (/api/notes)."""
    queryset = Grade.objects.all().select_related('evaluation__subject', 'student__user')
    serializer_class = GradeSerializer
    permission_classes = [IsEnseignantOrStaff]
    filterset_fields = ['evaluation', 'student', 'evaluation__classroom', 'evaluation__period']

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.is_authenticated:
            if user.role == 'ELEVE':
                return qs.filter(student__user=user)
            if user.role == 'PARENT':
                return qs.filter(student__parent=user)
            if user.role == 'ENSEIGNANT':
                return qs.filter(evaluation__teacher__user=user)
        return qs


@extend_schema(tags=['Bulletins Scolaires'])
class ReportCardViewSet(viewsets.ModelViewSet):
    """Génération et consultation des bulletins de notes (/api/bulletins)."""
    queryset = ReportCard.objects.all().select_related('student__user', 'classroom')
    serializer_class = ReportCardSerializer
    permission_classes = [ReadOnlyOrStaff]
    filterset_fields = ['student', 'classroom', 'period']

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset().order_by('classroom__name', 'period', 'rank', 'student__user__last_name', 'id')
        if user.is_authenticated:
            if user.role == 'ELEVE':
                return qs.filter(student__user=user)
            if user.role == 'PARENT':
                return qs.filter(student__parent=user)
            if user.role == 'ENSEIGNANT':
                profil = getattr(user, 'teacher_profile', None)
                classes = {c.id for c, _ in affectations(profil)} if profil else set()
                return qs.filter(classroom_id__in=classes)
        return qs

    @action(detail=True)
    def details(self, request, pk=None):
        """Moyennes par matière d'un bulletin."""
        report = self.get_object()
        return Response([
            {'subject': m.name, 'coefficient': m.coefficient, 'average': arrondi(moyenne)}
            for m, moyenne in moyennes_par_matiere(report.student, report.classroom_id, report.period)
        ])

    @action(detail=False, methods=['post'], permission_classes=[IsAdminOrGestionnaire])
    @transaction.atomic
    def calculate_for_class(self, request):
        """Génère les bulletins d'une classe pour une période."""
        classroom_id = request.data.get('classroom_id')
        period = request.data.get('period', 'Trimestre 1')

        if not classroom_id:
            return Response({'error': 'classroom_id est requis.'}, status=status.HTTP_400_BAD_REQUEST)

        students = StudentProfile.objects.filter(current_class_id=classroom_id)
        if not students.exists():
            return Response({'message': 'Aucun élève trouvé dans cette classe.'}, status=status.HTTP_404_NOT_FOUND)

        rankings = []
        for student in students:
            average = moyenne_generale(student, classroom_id, period)
            if average is None:
                # Plus aucune note : l'ancien bulletin n'est plus valable
                ReportCard.objects.filter(student=student, classroom_id=classroom_id, period=period).delete()
            else:
                rankings.append((student, average))

        rankings.sort(key=lambda item: item[1], reverse=True)

        rank, previous = 0, None
        for position, (student, average) in enumerate(rankings, start=1):
            if average != previous:
                rank, previous = position, average
            ReportCard.objects.update_or_create(
                student=student,
                classroom_id=classroom_id,
                period=period,
                defaults={
                    'general_average': average,
                    'rank': rank,
                    'total_students': len(rankings),
                    'decision': mention(average),
                },
            )

        return Response({
            'message': f"{len(rankings)} bulletins générés avec succès.",
            'period': period,
            'classroom_id': classroom_id
        }, status=status.HTTP_200_OK)
