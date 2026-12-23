from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from django.db.models import Avg, F
from django.utils import timezone
from drf_spectacular.utils import extend_schema

from authentication.models import User
from academics.models import Classroom, StudentProfile, TeacherProfile, Subject, Grade, ReportCard
from attendance.models import Attendance
from communication.models import Notification
from core.models import Project
from academics.services import moyenne_generale


@extend_schema(tags=['Dashboard & Rapports'])
class DashboardStatsView(APIView):
    """
    Fournit les statistiques dynamiques pour les tableaux de bord selon le rôle de l'utilisateur :
    - Administrateur & Gestionnaire (global)
    - Enseignant (ses classes, ses cours)
    - Élève & Parent (ses notes, ses absences)
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        role = user.role
        period = request.query_params.get('period', 'Trimestre 1')

        base_data = {
            'user': {
                'id': user.id,
                'username': user.username,
                'role': role,
                'full_name': user.get_full_name()
            }
        }

        if role in ['ADMIN', 'GESTIONNAIRE'] or user.is_superuser:
            data = {
                **base_data,
                'stats': {
                    'total_users': User.objects.count(),
                    'total_students': StudentProfile.objects.count(),
                    'total_teachers': TeacherProfile.objects.count(),
                    'total_classes': Classroom.objects.count(),
                    'total_subjects': Subject.objects.count(),
                    'total_projects': Project.objects.count(),
                    'total_absences_today': Attendance.objects.filter(status__in=['ABSENT', 'ABSENT_JUSTIFIE'], date=timezone.localdate()).count(),
                    'average_school_grade': Grade.objects.aggregate(
                        avg=Avg(F('score') * 20 / F('evaluation__max_score'))
                    )['avg'],
                },
                'recent_notifications': Notification.objects.all()[:5].values('id', 'title', 'created_at', 'target_role')
            }
            return Response(data)

        elif role == 'ENSEIGNANT':
            teacher = getattr(user, 'teacher_profile', None)
            classes_count = Classroom.objects.filter(timetables__teacher=teacher).distinct().count() if teacher else 0
            data = {
                **base_data,
                'stats': {
                    'my_classes_count': classes_count,
                    'evaluations_count': teacher.evaluations.count() if teacher else 0,
                    'timetables_count': teacher.timetables.count() if teacher else 0,
                }
            }
            return Response(data)

        elif role == 'ELEVE':
            student = getattr(user, 'student_profile', None)
            average = moyenne_generale(student, student.current_class_id, period) if student else None
            absences = Attendance.objects.filter(student=student, status__in=['ABSENT', 'ABSENT_JUSTIFIE']).count() if student else 0
            data = {
                **base_data,
                'student_info': {
                    'matricule': student.matricule if student else None,
                    'classroom': student.current_class.name if student and student.current_class else None,
                    'general_average': average,
                    'total_absences': absences
                }
            }
            return Response(data)

        elif role == 'PARENT':
            children = user.children.all()
            children_data = []
            for child in children:
                average = moyenne_generale(child, child.current_class_id, period)
                absences = Attendance.objects.filter(student=child, status__in=['ABSENT', 'ABSENT_JUSTIFIE']).count()
                children_data.append({
                    'id': child.id,
                    'full_name': child.user.get_full_name(),
                    'matricule': child.matricule,
                    'class': child.current_class.name if child.current_class else None,
                    'average': average,
                    'absences': absences
                })
            return Response({
                **base_data,
                'children': children_data
            })

        return Response(base_data)

