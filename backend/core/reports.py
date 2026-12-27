from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Classroom
from academics.services import arrondi, moyenne_generale
from authentication.permissions import IsAdminOrGestionnaire


@extend_schema(tags=['Dashboard & Rapports'])
class RapportClassesView(APIView):
    """Synthèse par classe pour une période (/api/rapports/classes?period=Trimestre 1)."""
    permission_classes = [IsAdminOrGestionnaire]

    def get(self, request):
        period = request.query_params.get('period', 'Trimestre 1')
        lignes = []
        for classe in Classroom.objects.select_related('school_year').order_by('school_year__name', 'name'):
            eleves = list(classe.students.select_related('user'))
            moyennes = [(moyenne_generale(e, classe.id, period), e) for e in eleves]
            moyennes = [(m, e) for m, e in moyennes if m is not None]
            presences = classe.attendances.aggregate(
                absences=Count('id', filter=Q(status='ABSENT')),
                justifiees=Count('id', filter=Q(status='ABSENT_JUSTIFIE')),
                retards=Count('id', filter=Q(status='RETARD')),
            )
            meilleur = max(moyennes, key=lambda x: x[0]) if moyennes else None
            lignes.append({
                'classroom': classe.id,
                'name': classe.name,
                'school_year': classe.school_year.name,
                'students': len(eleves),
                'graded': len(moyennes),
                'average': arrondi(sum(m for m, _ in moyennes) / len(moyennes)) if moyennes else None,
                'success_rate': round(100 * sum(m >= 10 for m, _ in moyennes) / len(moyennes)) if moyennes else None,
                'best_student': meilleur[1].user.get_full_name() if meilleur else None,
                **presences,
            })
        return Response(lignes)
