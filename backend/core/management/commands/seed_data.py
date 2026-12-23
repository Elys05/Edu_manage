from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import SchoolYear, Project
from academics.models import Classroom, Subject, TeacherProfile, StudentProfile, Evaluation, Grade
from attendance.models import Attendance
from communication.models import Notification
from datetime import date, time

User = get_user_model()


class Command(BaseCommand):
    help = "Initialise la base de donnees avec des donnees de demonstration conformes au CDC EduManage"

    def handle(self, *args, **kwargs):
        self.stdout.write("Initialisation des donnees EduManage...")

        # 1. Administrateur
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@edumanage.sn',
                'first_name': 'Ismaila',
                'last_name': 'OROU KARGA',
                'role': User.RoleChoices.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin_user.set_password('Admin@1234')
        admin_user.save()

        # 2. Gestionnaire
        gest_user, _ = User.objects.get_or_create(
            username='gestionnaire',
            defaults={
                'email': 'gestion@edumanage.sn',
                'first_name': 'Abdoulaye',
                'last_name': 'DIONE',
                'role': User.RoleChoices.GESTIONNAIRE,
                'is_staff': True,
            }
        )
        gest_user.set_password('Gestion@1234')
        gest_user.save()

        # 3. Annee scolaire
        year, _ = SchoolYear.objects.get_or_create(
            name='2026-2027',
            defaults={'start_date': date(2026, 9, 15), 'end_date': date(2027, 6, 30), 'is_current': True}
        )

        # 4. Matieres
        math, _ = Subject.objects.get_or_create(name='Mathematiques', code='MATH', defaults={'coefficient': 4.0})
        pc, _ = Subject.objects.get_or_create(name='Physique-Chimie', code='PC', defaults={'coefficient': 3.0})
        fr, _ = Subject.objects.get_or_create(name='Francais', code='FR', defaults={'coefficient': 3.0})
        ang, _ = Subject.objects.get_or_create(name='Anglais', code='ANG', defaults={'coefficient': 2.0})

        # 5. Enseignant
        prof_user, _ = User.objects.get_or_create(
            username='prof.diouf',
            defaults={
                'email': 'diouf@edumanage.sn',
                'first_name': 'El Hadji',
                'last_name': 'DIOUF',
                'role': User.RoleChoices.ENSEIGNANT,
            }
        )
        prof_user.set_password('Prof@1234')
        prof_user.save()

        prof_profile, _ = TeacherProfile.objects.get_or_create(
            user=prof_user,
            defaults={'matricule': 'ENS-2026-001', 'speciality': 'Mathematiques', 'qualification': 'Master Mathematiques'}
        )
        prof_profile.subjects.add(math, pc)

        # 6. Classe
        classe, _ = Classroom.objects.get_or_create(
            name='Terminale S2',
            school_year=year,
            defaults={'level': 'Lycee', 'capacity': 40, 'main_teacher': prof_user}
        )

        # 7. Parent
        parent_user, _ = User.objects.get_or_create(
            username='parent.boni',
            defaults={
                'email': 'parent.boni@example.com',
                'first_name': 'Marc',
                'last_name': 'BONI',
                'role': User.RoleChoices.PARENT,
            }
        )
        parent_user.set_password('Parent@1234')
        parent_user.save()

        # 8. Eleve
        eleve_user, _ = User.objects.get_or_create(
            username='christine.boni',
            defaults={
                'email': 'christine.boni@eleve.edumanage.sn',
                'first_name': 'Christine',
                'last_name': 'BONI',
                'role': User.RoleChoices.ELEVE,
            }
        )
        eleve_user.set_password('Eleve@1234')
        eleve_user.save()

        student_profile, _ = StudentProfile.objects.get_or_create(
            user=eleve_user,
            defaults={
                'matricule': 'ELV-2026-042',
                'current_class': classe,
                'parent': parent_user,
                'blood_group': 'O+'
            }
        )

        # 9. Evaluation & Note
        eval1, _ = Evaluation.objects.get_or_create(
            title='Devoir 1 - Algebre & Fonctions',
            classroom=classe,
            subject=math,
            defaults={
                'teacher': prof_profile,
                'evaluation_type': 'DEVOIR',
                'period': 'Trimestre 1',
                'date': date(2026, 10, 20),
                'coefficient': 2.0,
                'max_score': 20.0
            }
        )
        Grade.objects.get_or_create(
            evaluation=eval1,
            student=student_profile,
            defaults={'score': 16.5, 'comment': 'Tres bon travail, rigueur methodologique'}
        )

        # 10. Notifications
        Notification.objects.get_or_create(
            title='Bienvenue sur la plateforme EduManage',
            defaults={
                'message': 'Le portail numerique scolaire de l etablissement est desormais actif.',
                'target_role': 'ALL',
                'sender': admin_user
            }
        )

        # 11. Projet CDC
        Project.objects.get_or_create(
            title='Projet Scientifique et Robotique 2026',
            defaults={
                'description': 'Organisation d ateliers d informatique et de robotique pour les eleves de Terminale.',
                'category': 'Pedagogique',
                'created_by': admin_user,
                'status': 'EN_COURS'
            }
        )

        self.stdout.write(self.style.SUCCESS("Base de donnees initialisee avec succes !"))

