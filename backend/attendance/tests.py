from datetime import date, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from academics.models import Classroom, StudentProfile, TeacherProfile
from authentication.models import User
from core.models import SchoolYear

from .models import Attendance


class AppelTests(APITestCase):
    def setUp(self):
        year = SchoolYear.objects.create(name='2026-2027', start_date=date(2026, 9, 15), end_date=date(2027, 6, 30))

        def compte(nom, role):
            return User.objects.create_user(nom, f'{nom}@test.com', 'Secret#2026', role=role)

        self.prof = compte('prof', 'ENSEIGNANT')
        TeacherProfile.objects.create(user=self.prof, matricule='ENS-1')
        self.autre = compte('autre', 'ENSEIGNANT')
        TeacherProfile.objects.create(user=self.autre, matricule='ENS-2')
        self.gest = compte('gest', 'GESTIONNAIRE')
        self.classe = Classroom.objects.create(name='Tle D', level='Lycée', school_year=year, main_teacher=self.prof)
        # Le professeur principal n'a accès que s'il a une matière
        from academics.models import Subject
        self.prof.teacher_profile.subjects.add(Subject.objects.create(name='Maths', code='M'))
        self.eleve = StudentProfile.objects.create(
            user=compte('eleve', 'ELEVE'), matricule='ELV-1', current_class=self.classe
        )
        self.url = f'/api/absences/appel/?classroom={self.classe.id}&date={timezone.localdate()}'

    def appel(self, user, statut, url=None):
        self.client.force_authenticate(user)
        return self.client.put(url or self.url, [{'student': self.eleve.id, 'status': statut}], format='json')

    def test_appel_du_professeur(self):
        self.assertEqual(self.appel(self.prof, 'ABSENT').status_code, 200)
        self.assertEqual(Attendance.objects.get().status, 'ABSENT')

    def test_autre_professeur_refuse(self):
        self.assertEqual(self.appel(self.autre, 'ABSENT').status_code, 403)

    def test_eleve_ne_peut_pas_faire_l_appel(self):
        self.assertEqual(self.appel(self.eleve.user, 'PRESENT').status_code, 403)

    def test_date_future_refusee(self):
        demain = timezone.localdate() + timedelta(days=1)
        url = f'/api/absences/appel/?classroom={self.classe.id}&date={demain}'
        self.assertEqual(self.appel(self.prof, 'ABSENT', url).status_code, 400)

    def test_justification_reservee_a_l_administration(self):
        self.assertEqual(self.appel(self.prof, 'ABSENT_JUSTIFIE').status_code, 400)
        self.assertEqual(self.appel(self.gest, 'ABSENT_JUSTIFIE').status_code, 200)
        self.assertEqual(self.appel(self.prof, 'PRESENT').status_code, 400)
        self.assertEqual(Attendance.objects.get().status, 'ABSENT_JUSTIFIE')
