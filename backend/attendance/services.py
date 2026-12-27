from academics.models import Classroom
from academics.services import affectations

GESTION = ('ADMIN', 'GESTIONNAIRE')


def classes_autorisees(user):
    """Classes dont l'utilisateur peut faire l'appel."""
    if user.role in GESTION:
        return Classroom.objects.all()
    profil = getattr(user, 'teacher_profile', None)
    if user.role != 'ENSEIGNANT' or not profil:
        return Classroom.objects.none()
    return Classroom.objects.filter(id__in={classe.id for classe, _ in affectations(profil)})


def justification_interdite(user, ancien_statut, nouveau_statut):
    """Seule l'administration crée, modifie ou retire une justification."""
    if user.role in GESTION:
        return False
    return 'ABSENT_JUSTIFIE' in (ancien_statut, nouveau_statut)
