from django.db import models
from django.conf import settings
from academics.models import Classroom, StudentProfile


class Attendance(models.Model):
    """Enregistrement des présences, absences et retards."""
    STATUS_CHOICES = [
        ('PRESENT', 'Présent'),
        ('ABSENT', 'Absent non justifié'),
        ('ABSENT_JUSTIFIE', 'Absent justifié'),
        ('RETARD', 'En retard'),
    ]

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='attendances')
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PRESENT')
    reason = models.TextField('Motif / Justification', blank=True)
    delay_minutes = models.PositiveIntegerField('Minutes de retard', default=0)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='recorded_attendances')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Présence / Absence'
        verbose_name_plural = 'Présences & Absences'
        unique_together = ('student', 'date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.student} - {self.date} : {self.get_status_display()}"
