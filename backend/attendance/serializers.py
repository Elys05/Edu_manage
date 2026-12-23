from rest_framework import serializers
from .models import Attendance


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.user.get_full_name')
    student_matricule = serializers.ReadOnlyField(source='student.matricule')
    classroom_name = serializers.ReadOnlyField(source='classroom.name')
    recorded_by_name = serializers.ReadOnlyField(source='recorded_by.get_full_name')

    class Meta:
        model = Attendance
        fields = '__all__'
        read_only_fields = ['recorded_by', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['recorded_by'] = self.context['request'].user
        return super().create(validated_data)

