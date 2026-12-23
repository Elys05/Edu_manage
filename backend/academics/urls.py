from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ClassroomViewSet,
    SubjectViewSet,
    TeacherViewSet,
    StudentViewSet,
    TimetableViewSet,
    EvaluationViewSet,
    GradeViewSet,
    ReportCardViewSet
)

router = DefaultRouter()
router.register(r'classes', ClassroomViewSet, basename='classe')
router.register(r'matieres', SubjectViewSet, basename='matiere')
router.register(r'enseignants', TeacherViewSet, basename='enseignant')
router.register(r'eleves', StudentViewSet, basename='eleve')
router.register(r'emplois-du-temps', TimetableViewSet, basename='emploi-du-temps')
router.register(r'evaluations', EvaluationViewSet, basename='evaluation')
router.register(r'notes', GradeViewSet, basename='note')
router.register(r'bulletins', ReportCardViewSet, basename='bulletin')

urlpatterns = [
    path('', include(router.urls)),
]

