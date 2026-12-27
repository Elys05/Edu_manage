"""
URL configuration for config project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from core.dashboard import DashboardStatsView
from core.reports import RapportClassesView

urlpatterns = [
    # Administration Django
    path('admin/', admin.site.urls),

    # Endpoints API REST v1 selon le cahier des charges
    path('api/', include('authentication.urls')),
    path('api/', include('core.urls')),
    path('api/', include('academics.urls')),
    path('api/', include('attendance.urls')),
    path('api/', include('communication.urls')),

    # Dashboard & Statistiques
    path('api/dashboard/stats', DashboardStatsView.as_view(), name='dashboard-stats'),

    path('api/rapports/classes', RapportClassesView.as_view(), name='rapport-classes'),

    # Documentation API OpenAPI / Swagger & Redoc
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
