from django.db import models
from django.conf import settings


class Notification(models.Model):
    """Annonces générales ou notifications ciblées selon le CDC."""
    TARGET_ROLES = [
        ('ALL', 'Tous les utilisateurs'),
        ('ADMIN', 'Administrateurs'),
        ('GESTIONNAIRE', 'Gestionnaires'),
        ('ENSEIGNANT', 'Enseignants'),
        ('ELEVE', 'Élèves'),
        ('PARENT', 'Parents'),
    ]

    title = models.CharField('Titre', max_length=200)
    message = models.TextField('Contenu du message')
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_notifications'
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='received_notifications',
        help_text="Destinataire spécifique (laisser vide pour diffusion par rôle)"
    )
    target_role = models.CharField(
        max_length=20,
        choices=TARGET_ROLES,
        default='ALL',
        help_text="Diffuser à tous les membres d'un rôle donné"
    )
    # La lecture est propre à chaque utilisateur
    read_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='read_notifications')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} (Pour: {self.recipient or self.get_target_role_display()})"
