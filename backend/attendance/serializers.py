from django.utils import timezone
from rest_framework import serializers

from .models import Attendance
from .services import classes_autorisees, justification_interdite


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.user.get_full_name')
    student_matricule = serializers.ReadOnlyField(source='student.matricule')
    classroom_name = serializers.ReadOnlyField(source='classroom.name')
    recorded_by_name = serializers.ReadOnlyField(source='recorded_by.get_full_name')

    class Meta:
        model = Attendance
        fields = '__all__'
        read_only_fields = ['recorded_by', 'created_at', 'updated_at']

    def validate(self, attrs):
        def valeur(champ):
            return attrs.get(champ, getattr(self.instance, champ, None))

        user = self.context['request'].user
        classe = valeur('classroom')
        if not classes_autorisees(user).filter(id=classe.id).exists():
            raise serializers.ValidationError({'classroom': "Vous n'avez pas accès à cette classe."})
        if ('student' in attrs or 'classroom' in attrs) and valeur('student').current_class_id != classe.id:
            raise serializers.ValidationError({'student': "Cet élève n'est pas dans cette classe."})
        if valeur('date') > timezone.localdate():
            raise serializers.ValidationError({'date': 'La date ne peut pas être dans le futur.'})
        if justification_interdite(user, getattr(self.instance, 'status', None), valeur('status')):
            raise serializers.ValidationError({'status': "La justification est réservée à l'administration."})
        return attrs

    def create(self, validated_data):
        validated_data['recorded_by'] = self.context['request'].user
        return super().create(validated_data)


class LigneAppelSerializer(serializers.Serializer):
    student = serializers.IntegerField()
    status = serializers.ChoiceField(choices=Attendance.STATUS_CHOICES)
    reason = serializers.CharField(required=False, allow_blank=True, default='')
    delay_minutes = serializers.IntegerField(required=False, min_value=0, max_value=600, default=0)


class AppelSerializer(serializers.Serializer):
    classroom = serializers.IntegerField()
    date = serializers.DateField()
