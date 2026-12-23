from django.db import models
from django.conf import settings


class SchoolYear(models.Model):
    """Année scolaire (ex: 2026-2027)."""
    name = models.CharField(max_length=50, unique=True, help_text="Ex: 2026-2027")
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Année Scolaire"
        verbose_name_plural = "Années Scolaires"
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.name} {'(En cours)' if self.is_current else ''}"

    def save(self, *args, **kwargs):
        if self.is_current:
            SchoolYear.objects.exclude(id=self.id).update(is_current=False)
        super().save(*args, **kwargs)


class Project(models.Model):
    """
    Entité Project définie dans la section 9 et 10 du cahier des charges
    permettant la gestion de projets/activités scolaires ou institutionnels.
    """
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=100, default="Pédagogique")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_projects')
    status = models.CharField(
        max_length=50,
        choices=[('PLANIFIE', 'Planifié'), ('EN_COURS', 'En cours'), ('TERMINE', 'Terminé')],
        default='PLANIFIE'
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Projet"
        verbose_name_plural = "Projets"
        ordering = ['-created_at']

    def __str__(self):
        return self.title
