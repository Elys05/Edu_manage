from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema

from .serializers import (
    CustomTokenObtainPairSerializer,
    UserSerializer,
    ProfileSerializer,
    RegisterSerializer,
    PasswordChangeSerializer
)
from .permissions import IsAdminUserOnly

User = get_user_model()


@extend_schema(tags=['Authentification'])
class CustomLoginView(TokenObtainPairView):
    """Connexion et obtention des jetons JWT avec les données utilisateur."""
    serializer_class = CustomTokenObtainPairSerializer


@extend_schema(tags=['Authentification'])
class RegisterView(generics.CreateAPIView):
    """Inscription d'un nouvel utilisateur dans la plateforme EduManage."""
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer


@extend_schema(tags=['Authentification'])
class CurrentUserProfileView(APIView):
    """Récupération et modification du profil de l'utilisateur connecté."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = ProfileSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['Authentification'])
class PasswordChangeView(APIView):
    """Changement du mot de passe de l'utilisateur connecté."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=['Administration - Utilisateurs'])
class UserViewSet(viewsets.ModelViewSet):
    """Gestion des comptes utilisateurs par l'administration."""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUserOnly]
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['date_joined', 'username', 'role']