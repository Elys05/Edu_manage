from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    sender_name = serializers.ReadOnlyField(source='sender.get_full_name')
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        exclude = ['read_by']
        read_only_fields = ['sender', 'created_at']

    def get_is_read(self, notification):
        return notification.read_by.filter(pk=self.context['request'].user.pk).exists()

    def create(self, validated_data):
        validated_data['sender'] = self.context['request'].user
        return super().create(validated_data)

