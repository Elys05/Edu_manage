from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from .views import CustomLoginView, RegisterView, CurrentUserProfileView, PasswordChangeView, UserViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')

urlpatterns = [
    # Auth endpoints selon CDC
    path('auth/login', CustomLoginView.as_view(), name='token_obtain_pair'),
    path('auth/register', RegisterView.as_view(), name='auth_register'),
    path('auth/refresh', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/profile', CurrentUserProfileView.as_view(), name='auth_profile'),

    path('auth/password', PasswordChangeView.as_view(), name='auth_password'),

    # Routers
    path('', include(router.urls)),
]

