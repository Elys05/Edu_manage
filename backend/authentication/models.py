from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class RoleChoices(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrateur'
        GESTIONNAIRE = 'GESTIONNAIRE', 'Gestionnaire / Personnel Administratif'
        ENSEIGNANT = 'ENSEIGNANT', 'Enseignant'
        ELEVE = 'ELEVE', 'Élève / Étudiant'
        PARENT = 'PARENT', 'Parent'

    email = models.EmailField('Adresse email', unique=True)
    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.ELEVE,
        help_text="Rôle utilisateur définissant les autorisations dans EduManage"
    )
    phone = models.CharField('Téléphone', max_length=25, blank=True, null=True)
    address = models.CharField('Adresse', max_length=255, blank=True, null=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    date_of_birth = models.DateField('Date de naissance', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    REQUIRED_FIELDS = ['email', 'role']

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
