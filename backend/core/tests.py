from rest_framework.test import APITestCase

from academics.models import Classroom
from authentication.models import User
from core.models import SchoolYear


class RapportTests(APITestCase):
    def test_reserve_a_l_administration(self):
        year = SchoolYear.objects.create(name='2030-2031', start_date='2030-09-01', end_date='2031-07-01')
        Classroom.objects.create(name='Tle C', level='Lycée', school_year=year)
        eleve = User.objects.create_user('e', 'e@test.com', 'Secret#2026')
        self.client.force_authenticate(eleve)
        self.assertEqual(self.client.get('/api/rapports/classes').status_code, 403)

        chef = User.objects.create_user('chef', 'c@test.com', 'Secret#2026', role='GESTIONNAIRE')
        self.client.force_authenticate(chef)
        ligne = self.client.get('/api/rapports/classes').data[0]
        self.assertEqual((ligne['students'], ligne['average'], ligne['absences']), (0, None, 0))
