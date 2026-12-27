from rest_framework import viewsets, permissions
from drf_spectacular.utils import extend_schema
from .models import SchoolYear, Project
from .serializers import SchoolYearSerializer, ProjectSerializer
from authentication.permissions import ReadOnlyOrStaff
from .mixins import SuppressionProtegee


@extend_schema(tags=['Années Scolaires'])
class SchoolYearViewSet(SuppressionProtegee, viewsets.ModelViewSet):
    dependances = {'classes': 'classes'}
    queryset = SchoolYear.objects.all()
    serializer_class = SchoolYearSerializer
    permission_classes = [ReadOnlyOrStaff]


@extend_schema(tags=['Projets / Données Principales'])
class ProjectViewSet(viewsets.ModelViewSet):
    """
    CRUD sur les projets selon le CDC (/api/projects).
    """
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [ReadOnlyOrStaff]
    filterset_fields = ['status', 'category']
    search_fields = ['title', 'description', 'category']
