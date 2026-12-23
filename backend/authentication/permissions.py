from rest_framework import permissions


class IsAdminUserOnly(permissions.BasePermission):
    """Accès réservé uniquement aux administrateurs système."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.user.role == 'ADMIN' or request.user.is_superuser))


class IsAdminOrGestionnaire(permissions.BasePermission):
    """Accès réservé à l'administration et au personnel de gestion."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return bool(request.user.role in ['ADMIN', 'GESTIONNAIRE'] or request.user.is_superuser)


class IsEnseignant(permissions.BasePermission):
    """Accès réservé aux enseignants."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'ENSEIGNANT')


class IsEnseignantOrStaff(permissions.BasePermission):
    """Accès réservé aux enseignants, gestionnaires ou administrateurs."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return bool(request.user.role in ['ADMIN', 'GESTIONNAIRE', 'ENSEIGNANT'] or request.user.is_superuser)


class ReadOnlyOrStaff(permissions.BasePermission):
    """Lecture pour tous les utilisateurs connectés, modification réservée au staff/gestionnaires."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user.role in ['ADMIN', 'GESTIONNAIRE'] or request.user.is_superuser)

