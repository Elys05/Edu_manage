from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AttendanceViewSet

router = DefaultRouter()
router.register(r'absences', AttendanceViewSet, basename='absence')

urlpatterns = [
    path('', include(router.urls)),
]

