from django.db import models
from django.conf import settings
from core.models import SchoolYear


class Classroom(models.Model):
    """Classe (ex: Seconde A, Terminale S1, 6ème B)."""
    name = models.CharField('Nom de la classe', max_length=100)
    level = models.CharField('Niveau', max_length=50, help_text='Ex: Collège, Lycée, Primaire')
    capacity = models.PositiveIntegerField('Capacité max', default=45)
    school_year = models.ForeignKey(SchoolYear, on_delete=models.CASCADE, related_name='classes')
    main_teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='main_classes',
        limit_choices_to={'role': 'ENSEIGNANT'}
    )

    class Meta:
        verbose_name = 'Classe'
        verbose_name_plural = 'Classes'
        unique_together = ('name', 'school_year')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.school_year.name})"


class Subject(models.Model):
    """Matière enseignée (ex: Mathématiques, Français, SVT, Anglais)."""
    name = models.CharField('Nom de la matière', max_length=100, unique=True)
    code = models.CharField('Code matière', max_length=20, unique=True)
    coefficient = models.DecimalField('Coefficient par défaut', max_digits=4, decimal_places=2, default=1.0)
    description = models.TextField('Description', blank=True)

    class Meta:
        verbose_name = 'Matière'
        verbose_name_plural = 'Matières'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class TeacherProfile(models.Model):
    """Profil Enseignant avec spécialités et affectations."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teacher_profile',
        limit_choices_to={'role': 'ENSEIGNANT'}
    )
    matricule = models.CharField('Matricule enseignant', max_length=50, unique=True)
    speciality = models.CharField('Spécialité principale', max_length=100, blank=True)
    qualification = models.CharField('Diplôme / Qualification', max_length=100, blank=True)
    subjects = models.ManyToManyField(Subject, related_name='teachers', blank=True)

    class Meta:
        verbose_name = 'Profil Enseignant'
        verbose_name_plural = 'Profils Enseignants'

    def __str__(self):
        return f"Prof. {self.user.get_full_name()} ({self.matricule})"


class StudentProfile(models.Model):
    """Profil Élève / Étudiant."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_profile',
        limit_choices_to={'role': 'ELEVE'}
    )
    matricule = models.CharField('Matricule élève', max_length=50, unique=True)
    current_class = models.ForeignKey(
        Classroom,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students'
    )
    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
        limit_choices_to={'role': 'PARENT'}
    )
    blood_group = models.CharField('Groupe sanguin', max_length=5, blank=True)
    emergency_contact = models.CharField('Contact d urgence', max_length=100, blank=True)

    class Meta:
        verbose_name = 'Profil Élève'
        verbose_name_plural = 'Profils Élèves'

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.matricule})"


class Timetable(models.Model):
    """Emploi du temps par créneau horaire."""
    DAYS_OF_WEEK = [
        ('LUNDI', 'Lundi'),
        ('MARDI', 'Mardi'),
        ('MERCREDI', 'Mercredi'),
        ('JEUDI', 'Jeudi'),
        ('VENDREDI', 'Vendredi'),
        ('SAMEDI', 'Samedi'),
    ]
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='timetables')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='timetables')
    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name='timetables')
    day_of_week = models.CharField('Jour', max_length=10, choices=DAYS_OF_WEEK)
    start_time = models.TimeField('Heure début')
    end_time = models.TimeField('Heure fin')
    room_number = models.CharField('Salle de cours', max_length=50, blank=True)

    class Meta:
        verbose_name = 'Emploi du temps'
        verbose_name_plural = 'Emplois du temps'
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return f"{self.classroom.name} - {self.subject.name} ({self.day_of_week} {self.start_time}-{self.end_time})"


class Evaluation(models.Model):
    """Évaluation (Contrôle continu, Devoir surveillé, Examen)."""
    EVALUATION_TYPES = [
        ('INTERRO', 'Interrogation écrite'),
        ('DEVOIR', 'Devoir surveillé'),
        ('EXAMEN', 'Examen trimestriel / semestriel'),
        ('TP', 'Travaux Pratiques'),
    ]
    title = models.CharField('Titre de l évaluation', max_length=150)
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='evaluations')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='evaluations')
    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name='evaluations')
    evaluation_type = models.CharField(max_length=20, choices=EVALUATION_TYPES, default='DEVOIR')
    period = models.CharField('Période (ex: Trimestre 1)', max_length=50, default='Trimestre 1')
    date = models.DateField()
    coefficient = models.DecimalField(max_digits=4, decimal_places=2, default=1.0)
    max_score = models.DecimalField('Note maximale', max_digits=5, decimal_places=2, default=20.00)

    class Meta:
        verbose_name = 'Évaluation'
        verbose_name_plural = 'Évaluations'
        ordering = ['-date']

    def __str__(self):
        return f"{self.title} - {self.classroom.name} - {self.subject.name}"


class Grade(models.Model):
    """Note attribuée à un élève pour une évaluation."""
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name='grades')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='grades')
    score = models.DecimalField('Note obtenue', max_digits=5, decimal_places=2)
    comment = models.CharField('Appréciation', max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Note'
        verbose_name_plural = 'Notes'
        unique_together = ('evaluation', 'student')

    def __str__(self):
        return f"{self.student} : {self.score}/{self.evaluation.max_score} ({self.evaluation.subject.name})"


class ReportCard(models.Model):
    """Bulletin scolaire récapitulatif pour un élève et une période."""
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='report_cards')
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='report_cards')
    period = models.CharField('Période (Trimestre 1, Semestre 1...)', max_length=50)
    general_average = models.DecimalField('Moyenne générale', max_digits=4, decimal_places=2, null=True, blank=True)
    rank = models.PositiveIntegerField('Rang', null=True, blank=True)
    total_students = models.PositiveIntegerField('Effectif', null=True, blank=True)
    teacher_appreciation = models.TextField('Appréciation globale', blank=True)
    decision = models.CharField('Décision du conseil', max_length=100, blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Bulletin scolaire'
        verbose_name_plural = 'Bulletins scolaires'
        unique_together = ('student', 'classroom', 'period')
        ordering = ['-generated_at']

    def __str__(self):
        return f"Bulletin {self.period} - {self.student} (Moy: {self.general_average})"
