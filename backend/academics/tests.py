from datetime import date
from decimal import Decimal

from rest_framework.test import APITestCase

from authentication.models import User
from core.models import SchoolYear
from .models import Classroom, Evaluation, Grade, StudentProfile, Subject, TeacherProfile
from .services import moyenne_generale


class NotesTests(APITestCase):
    def setUp(self):
        year = SchoolYear.objects.create(name='2026-2027', start_date=date(2026, 9, 15), end_date=date(2027, 6, 30))
        self.classe = Classroom.objects.create(name='Tle D', level='Lycée', school_year=year)
        math = Subject.objects.create(name='Mathématiques', code='MATH', coefficient=4)
        self.prof = User.objects.create_user('prof', 'p@test.com', 'Secret#2026', role='ENSEIGNANT')
        teacher = TeacherProfile.objects.create(user=self.prof, matricule='ENS-1')
        user = User.objects.create_user('eleve', 'e@test.com', 'Secret#2026')
        self.eleve = StudentProfile.objects.create(user=user, matricule='ELV-1', current_class=self.classe)
        commun = {'classroom': self.classe, 'subject': math, 'teacher': teacher, 'date': date(2026, 10, 20)}
        self.devoir = Evaluation.objects.create(title='Devoir', coefficient=2, max_score=20, **commun)
        self.interro = Evaluation.objects.create(title='Interro', coefficient=1, max_score=10, **commun)

    def test_moyenne_ponderee(self):
        Grade.objects.create(evaluation=self.devoir, student=self.eleve, score=10)
        Grade.objects.create(evaluation=self.interro, student=self.eleve, score=10)
        self.assertEqual(moyenne_generale(self.eleve, self.classe.id, 'Trimestre 1'), Decimal('13.33'))

    def test_sans_note(self):
        self.assertIsNone(moyenne_generale(self.eleve, self.classe.id, 'Trimestre 1'))

    def test_note_hors_bareme_refusee(self):
        self.client.force_authenticate(self.prof)
        data = {'evaluation': self.interro.id, 'student': self.eleve.id, 'score': 11}
        self.assertEqual(self.client.post('/api/notes/', data, format='json').status_code, 400)

    def test_enseignant_limite_a_ses_evaluations(self):
        autre = User.objects.create_user('autre', 'a@test.com', 'Secret#2026', role='ENSEIGNANT')
        TeacherProfile.objects.create(user=autre, matricule='ENS-2')
        self.client.force_authenticate(autre)
        url = f'/api/evaluations/{self.devoir.id}/notes/'
        self.assertEqual(self.client.get(url).status_code, 404)
        data = {'evaluation': self.devoir.id, 'student': self.eleve.id, 'score': 12}
        self.assertEqual(self.client.post('/api/notes/', data, format='json').status_code, 400)

    def test_saisie_groupee(self):
        self.client.force_authenticate(self.prof)
        url = f'/api/evaluations/{self.devoir.id}/notes/'
        ligne = {'student': self.eleve.id, 'score': 15}
        self.assertEqual(self.client.put(url, [ligne], format='json').status_code, 200)
        self.assertEqual(Grade.objects.get().score, 15)
        self.assertEqual(self.client.put(url, [{**ligne, 'score': 25}], format='json').status_code, 400)
        self.assertEqual(Grade.objects.get().score, 15)
        self.client.put(url, [{**ligne, 'score': None}], format='json')
        self.assertFalse(Grade.objects.exists())

    def test_bulletins_ex_aequo_et_acces(self):
        def nouvel_eleve(nom):
            user = User.objects.create_user(nom, f'{nom}@test.com', 'Secret#2026')
            return StudentProfile.objects.create(user=user, matricule=nom, current_class=self.classe)

        notes = [(self.eleve, 15), (nouvel_eleve('b'), 15), (nouvel_eleve('c'), 8)]
        for eleve, score in notes:
            Grade.objects.create(evaluation=self.devoir, student=eleve, score=score)

        gest = User.objects.create_user('gest', 'g@test.com', 'Secret#2026', role='GESTIONNAIRE')
        self.client.force_authenticate(gest)
        data = {'classroom_id': self.classe.id, 'period': 'Trimestre 1'}
        response = self.client.post('/api/bulletins/calculate_for_class/', data, format='json')
        self.assertEqual(response.status_code, 200)
        cartes = self.client.get('/api/bulletins/').data['results']
        self.assertEqual([c['rank'] for c in cartes], [1, 1, 3])
        self.assertEqual(cartes[2]['decision'], 'Insuffisant')

        self.client.force_authenticate(self.eleve.user)
        self.assertEqual(self.client.get('/api/bulletins/').data['count'], 1)
        autre = next(c for c in cartes if c['student'] != self.eleve.id)
        self.assertEqual(self.client.get(f"/api/bulletins/{autre['id']}/details/").status_code, 404)

    def test_classes_et_matieres(self):
        self.client.force_authenticate(self.prof)
        matiere = {'name': 'SVT', 'code': 'SVT', 'coefficient': 2}
        self.assertEqual(self.client.post('/api/matieres/', matiere, format='json').status_code, 403)

        gest = User.objects.create_user('gest2', 'g2@test.com', 'Secret#2026', role='GESTIONNAIRE')
        self.client.force_authenticate(gest)
        self.assertEqual(self.client.post('/api/matieres/', matiere, format='json').status_code, 201)
        nul = {'name': 'EPS', 'code': 'EPS', 'coefficient': 0}
        self.assertEqual(self.client.post('/api/matieres/', nul, format='json').status_code, 400)
        doublon = {'name': 'Tle D', 'level': 'Lycée', 'school_year': self.classe.school_year_id}
        self.assertEqual(self.client.post('/api/classes/', doublon, format='json').status_code, 400)

    def test_coordonnees_enseignants_masquees(self):
        self.client.force_authenticate(self.eleve.user)
        fiche = self.client.get('/api/enseignants/').data['results'][0]
        self.assertNotIn('email', fiche['user_details'])
        self.assertNotIn('phone', fiche['user_details'])

    def test_emploi_du_temps_sans_conflit(self):
        gest = User.objects.create_user('gest3', 'g3@test.com', 'Secret#2026', role='GESTIONNAIRE')
        self.client.force_authenticate(gest)
        creneau = {
            'classroom': self.classe.id, 'subject': self.devoir.subject_id, 'teacher': self.devoir.teacher_id,
            'day_of_week': 'LUNDI', 'start_time': '08:00', 'end_time': '10:00', 'room_number': 'S1',
        }

        def statut(**changes):
            data = {**creneau, **changes}
            return self.client.post('/api/emplois-du-temps/', data, format='json').status_code

        self.assertEqual(statut(), 201)
        self.assertEqual(statut(start_time='09:00', end_time='11:00'), 400)
        self.assertEqual(statut(start_time='10:00', end_time='09:00'), 400)
        self.assertEqual(statut(start_time='10:00', end_time='12:00'), 201)

        self.client.force_authenticate(self.eleve.user)
        self.assertEqual(self.client.get('/api/emplois-du-temps/').data['count'], 2)


class ModificationSuppressionTests(APITestCase):
    def setUp(self):
        admin = User.objects.create_user('chef', 'chef@test.com', 'Secret#2026', role='ADMIN')
        self.client.force_authenticate(admin)
        year = SchoolYear.objects.create(name='2030-2031', start_date='2030-09-01', end_date='2031-07-01')
        self.classe = Classroom.objects.create(name='Tle C', level='Lycée', school_year=year)
        compte = User.objects.create_user('eleve1', 'eleve1@test.com', 'Secret#2026', role='ELEVE')
        self.eleve = StudentProfile.objects.create(user=compte, matricule='E1', current_class=self.classe)

    def test_modification_de_la_fiche_et_du_compte(self):
        url = f'/api/eleves/{self.eleve.id}/'
        res = self.client.patch(url, {'first_name': 'Awa', 'phone': None, 'current_class': None, 'user': 999}, format='json')
        self.assertEqual(res.status_code, 200)
        self.eleve.refresh_from_db()
        self.assertEqual(self.eleve.user.first_name, 'Awa')
        self.assertIsNone(self.eleve.current_class)
        res = self.client.patch(url, {'email': 'chef@test.com'}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_suppression_protegee(self):
        url = f'/api/classes/{self.classe.id}/'
        self.assertEqual(self.client.delete(url).status_code, 409)
        self.assertEqual(self.client.delete(f'/api/eleves/{self.eleve.id}/').status_code, 204)
        self.assertFalse(User.objects.filter(username='eleve1').exists())
        self.assertEqual(self.client.delete(url).status_code, 204)
