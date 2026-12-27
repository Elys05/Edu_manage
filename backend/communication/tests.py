from rest_framework.test import APITestCase

from authentication.models import User

from .models import Notification


class NotificationTests(APITestCase):
    def setUp(self):
        def compte(nom):
            return User.objects.create_user(nom, f'{nom}@test.com', 'Secret#2026')

        self.a, self.b = compte('a'), compte('b')

    def test_message_prive_invisible_pour_les_autres(self):
        Notification.objects.create(title='Privé', message='x', recipient=self.a)
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get('/api/notifications/').data['count'], 0)

    def test_lecture_propre_a_chacun(self):
        annonce = Notification.objects.create(title='Annonce', message='x')
        self.client.force_authenticate(self.a)
        self.client.post(f'/api/notifications/{annonce.id}/mark_as_read/')
        self.assertEqual(self.client.get('/api/notifications/unread_count/').data['count'], 0)
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get('/api/notifications/unread_count/').data['count'], 1)
