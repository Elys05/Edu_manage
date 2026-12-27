from rest_framework.test import APITestCase

from .models import User


class RolesTests(APITestCase):
    def test_inscription_admin_ignoree(self):
        data = {'username': 'x', 'email': 'x@test.com', 'role': 'ADMIN',
                'password': 'Secret#2026', 'password_confirm': 'Secret#2026'}
        response = self.client.post('/api/auth/register', data, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.objects.get(username='x').role, 'ELEVE')

    def test_eleve_ne_change_pas_son_role(self):
        eleve = User.objects.create_user('eleve', 'e@test.com', 'Secret#2026')
        self.client.force_authenticate(eleve)
        self.client.put('/api/auth/profile', {'role': 'ADMIN'}, format='json')
        eleve.refresh_from_db()
        self.assertEqual(eleve.role, 'ELEVE')

    def test_gestionnaire_sans_acces_aux_comptes(self):
        gest = User.objects.create_user('gest', 'g@test.com', 'Secret#2026', role='GESTIONNAIRE')
        self.client.force_authenticate(gest)
        self.assertEqual(self.client.get('/api/users/').status_code, 403)

    def test_mot_de_passe_trop_faible_refuse(self):
        data = {'username': 'y', 'email': 'y@test.com', 'password': '123456', 'password_confirm': '123456'}
        self.assertEqual(self.client.post('/api/auth/register', data, format='json').status_code, 400)

    def test_changement_de_mot_de_passe(self):
        user = User.objects.create_user('z', 'z@test.com', 'Secret#2026')
        self.client.force_authenticate(user)
        data = {'old_password': 'faux', 'new_password': 'Lagune#2027'}
        self.assertEqual(self.client.post('/api/auth/password', data, format='json').status_code, 400)
        data['old_password'] = 'Secret#2026'
        self.assertEqual(self.client.post('/api/auth/password', data, format='json').status_code, 204)
        user.refresh_from_db()
        self.assertTrue(user.check_password('Lagune#2027'))


class ComptesTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user('chef', 'chef@test.com', 'Secret#2026', role='ADMIN')
        self.client.force_authenticate(self.admin)

    def test_creation_et_protections(self):
        data = {'username': 'n', 'email': 'n@test.com', 'role': 'PARENT', 'password': 'Lagune#2027'}
        res = self.client.post('/api/users/', data, format='json')
        self.assertEqual(res.status_code, 201)
        self.assertTrue(User.objects.get(username='n').check_password('Lagune#2027'))
        moi = f'/api/users/{self.admin.id}/'
        self.assertEqual(self.client.patch(moi, {'is_active': False}, format='json').status_code, 400)
        self.assertEqual(self.client.delete(moi).status_code, 405)

    def test_rattachement_fiche_eleve(self):
        compte = User.objects.create_user('inscrit', 'i@test.com', 'Secret#2026')
        url = f'/api/users/{compte.id}/fiche/'
        res = self.client.post(url, {'matricule': 'M9'}, format='json')
        self.assertEqual(res.data['fiche'], 'ok')
        self.assertEqual(self.client.post(url, {'matricule': 'M10'}, format='json').status_code, 400)
        res = self.client.patch(f'/api/users/{compte.id}/', {'role': 'PARENT'}, format='json')
        self.assertEqual(res.status_code, 400)
