from django.db import transaction
from rest_framework.validators import UniqueValidator
from rest_framework import serializers
from .models import Classroom, Subject, TeacherProfile, StudentProfile, Timetable, Evaluation, Grade, ReportCard
from authentication.serializers import UserSerializer
from authentication.models import User
from .services import est_affecte


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'

    def validate_coefficient(self, value):
        if value <= 0:
            raise serializers.ValidationError('Le coefficient doit être supérieur à 0.')
        return value


class ClassroomSerializer(serializers.ModelSerializer):
    school_year_name = serializers.ReadOnlyField(source='school_year.name')
    main_teacher_name = serializers.ReadOnlyField(source='main_teacher.get_full_name')
    students_count = serializers.IntegerField(source='students.count', read_only=True)

    class Meta:
        model = Classroom
        fields = '__all__'


class CompteModifiable(serializers.ModelSerializer):
    """Permet de modifier l'identité du compte depuis la fiche élève ou enseignant."""
    first_name = serializers.CharField(source='user.first_name', max_length=150, write_only=True)
    last_name = serializers.CharField(source='user.last_name', max_length=150, write_only=True)
    email = serializers.EmailField(source='user.email', write_only=True)
    phone = serializers.CharField(source='user.phone', max_length=25, allow_blank=True, allow_null=True, write_only=True)

    def validate_email(self, value):
        autres = User.objects.filter(email__iexact=value)
        if self.instance:
            autres = autres.exclude(pk=self.instance.user_id)
        if autres.exists():
            raise serializers.ValidationError('Cet email est déjà utilisé.')
        return value

    @transaction.atomic
    def update(self, instance, validated_data):
        compte = validated_data.pop('user', {})
        for champ, valeur in compte.items():
            setattr(instance.user, champ, valeur)
        if compte:
            instance.user.save(update_fields=list(compte))
        return super().update(instance, validated_data)


class TeacherProfileSerializer(CompteModifiable):
    user_details = UserSerializer(source='user', read_only=True)
    subjects_details = SubjectSerializer(source='subjects', many=True, read_only=True)

    class Meta:
        model = TeacherProfile
        fields = '__all__'
        read_only_fields = ['user']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        if request and request.user.role not in ('ADMIN', 'GESTIONNAIRE'):
            # Coordonnées personnelles réservées à l'administration
            details = data['user_details']
            data['user_details'] = {k: details[k] for k in ('id', 'first_name', 'last_name')}
        return data


class StudentProfileSerializer(CompteModifiable):
    user_details = UserSerializer(source='user', read_only=True)
    classroom_name = serializers.ReadOnlyField(source='current_class.name')
    parent_name = serializers.ReadOnlyField(source='parent.get_full_name')

    class Meta:
        model = StudentProfile
        fields = '__all__'
        read_only_fields = ['user']

class StudentCreateSerializer(serializers.Serializer):
    """Permet de créer un élève avec son compte utilisateur en une seule requête."""
    username = serializers.CharField(max_length=150, validators=[UniqueValidator(User.objects.all())])
    email = serializers.EmailField(validators=[UniqueValidator(User.objects.all())])
    password = serializers.CharField(write_only=True, min_length=6)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=25, required=False, allow_blank=True)
    address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    matricule = serializers.CharField(max_length=50, validators=[UniqueValidator(StudentProfile.objects.all())])
    current_class_id = serializers.IntegerField(required=False, allow_null=True)
    parent_id = serializers.IntegerField(required=False, allow_null=True)
    blood_group = serializers.CharField(max_length=5, required=False, allow_blank=True)
    emergency_contact = serializers.CharField(max_length=100, required=False, allow_blank=True)

    @transaction.atomic
    def create(self, validated_data):
        matricule = validated_data.pop('matricule')
        current_class_id = validated_data.pop('current_class_id', None)
        parent_id = validated_data.pop('parent_id', None)
        blood_group = validated_data.pop('blood_group', '')
        emergency_contact = validated_data.pop('emergency_contact', '')
        password = validated_data.pop('password')

        user = User.objects.create_user(
            role=User.RoleChoices.ELEVE,
            password=password,
            **validated_data
        )

        student_profile = StudentProfile.objects.create(
            user=user,
            matricule=matricule,
            current_class_id=current_class_id,
            parent_id=parent_id,
            blood_group=blood_group,
            emergency_contact=emergency_contact
        )
        return student_profile

class TeacherCreateSerializer(serializers.Serializer):
    """Permet de créer un enseignant avec son compte utilisateur."""
    username = serializers.CharField(max_length=150, validators=[UniqueValidator(User.objects.all())])
    email = serializers.EmailField(validators=[UniqueValidator(User.objects.all())])
    password = serializers.CharField(write_only=True, min_length=6)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=25, required=False, allow_blank=True)
    address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    matricule = serializers.CharField(max_length=50, validators=[UniqueValidator(TeacherProfile.objects.all())])
    speciality = serializers.CharField(max_length=100, required=False, allow_blank=True)
    qualification = serializers.CharField(max_length=100, required=False, allow_blank=True)
    subject_ids = serializers.ListField(child=serializers.IntegerField(), required=False)
    
    @transaction.atomic
    def create(self, validated_data):
        matricule = validated_data.pop('matricule')
        speciality = validated_data.pop('speciality', '')
        qualification = validated_data.pop('qualification', '')
        subject_ids = validated_data.pop('subject_ids', [])
        password = validated_data.pop('password')

        user = User.objects.create_user(
            role=User.RoleChoices.ENSEIGNANT,
            password=password,
            **validated_data
        )

        teacher_profile = TeacherProfile.objects.create(
            user=user,
            matricule=matricule,
            speciality=speciality,
            qualification=qualification
        )
        if subject_ids:
            teacher_profile.subjects.set(subject_ids)
        return teacher_profile


class TimetableSerializer(serializers.ModelSerializer):
    classroom_name = serializers.ReadOnlyField(source='classroom.name')
    subject_name = serializers.ReadOnlyField(source='subject.name')
    teacher_name = serializers.ReadOnlyField(source='teacher.user.get_full_name')

    class Meta:
        model = Timetable
        fields = '__all__'

    def validate(self, attrs):
        def valeur(champ):
            return attrs.get(champ, getattr(self.instance, champ, None))

        debut, fin = valeur('start_time'), valeur('end_time')
        if fin <= debut:
            raise serializers.ValidationError({'end_time': "L'heure de fin doit suivre l'heure de début."})

        # Deux créneaux se chevauchent si chacun commence avant la fin de l'autre
        chevauchements = Timetable.objects.filter(
            day_of_week=valeur('day_of_week'), start_time__lt=fin, end_time__gt=debut
        )
        if self.instance:
            chevauchements = chevauchements.exclude(pk=self.instance.pk)

        if chevauchements.filter(classroom=valeur('classroom')).exists():
            raise serializers.ValidationError({'classroom': 'Cette classe a déjà cours à cette heure.'})
        if chevauchements.filter(teacher=valeur('teacher')).exists():
            raise serializers.ValidationError({'teacher': 'Cet enseignant a déjà cours à cette heure.'})
        salle = valeur('room_number')
        if salle and chevauchements.filter(room_number__iexact=salle).exists():
            raise serializers.ValidationError({'room_number': 'Cette salle est déjà occupée à cette heure.'})
        return attrs


class EvaluationSerializer(serializers.ModelSerializer):
    classroom_name = serializers.ReadOnlyField(source='classroom.name')
    subject_name = serializers.ReadOnlyField(source='subject.name')
    teacher_name = serializers.ReadOnlyField(source='teacher.user.get_full_name')

    class Meta:
        model = Evaluation
        fields = '__all__'
        extra_kwargs = {'teacher': {'required': False}}

    def validate(self, attrs):
        def valeur(champ):
            return attrs.get(champ, getattr(self.instance, champ, None))

        user = self.context['request'].user
        if user.role == 'ENSEIGNANT':
            profil = getattr(user, 'teacher_profile', None)
            if not profil or not est_affecte(profil, valeur('classroom'), valeur('subject')):
                raise serializers.ValidationError(
                    {'classroom': "Vous n'enseignez pas cette matière dans cette classe."}
                )
            attrs['teacher'] = profil
        elif not valeur('teacher'):
            raise serializers.ValidationError({'teacher': 'Ce champ est obligatoire.'})

        for champ in ('max_score', 'coefficient'):
            if champ in attrs and attrs[champ] <= 0:
                raise serializers.ValidationError({champ: 'La valeur doit être supérieure à 0.'})
        return attrs
class GradeSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.user.get_full_name')
    student_matricule = serializers.ReadOnlyField(source='student.matricule')
    subject_name = serializers.ReadOnlyField(source='evaluation.subject.name')
    evaluation_title = serializers.ReadOnlyField(source='evaluation.title')
    max_score = serializers.ReadOnlyField(source='evaluation.max_score')

    class Meta:
        model = Grade
        fields = '__all__'

    def validate(self, attrs):
        evaluation = attrs.get('evaluation') or self.instance.evaluation
        student = attrs.get('student') or self.instance.student
        user = self.context['request'].user
        if user.role == 'ENSEIGNANT' and evaluation.teacher.user_id != user.id:
            raise serializers.ValidationError({'evaluation': "Cette évaluation n'est pas la vôtre."})
        if ('student' in attrs or 'evaluation' in attrs) and student.current_class_id != evaluation.classroom_id:
            raise serializers.ValidationError({'student': "Cet élève n'est pas dans la classe évaluée."})
        score = attrs.get('score', getattr(self.instance, 'score', None))
        if not 0 <= score <= evaluation.max_score:
            raise serializers.ValidationError(
                {'score': f'La note doit être comprise entre 0 et {evaluation.max_score}.'}
            )
        return attrs

class SaisieNoteSerializer(serializers.Serializer):
    """Une ligne de la saisie groupée. Une note vide (null) efface la note."""
    student = serializers.IntegerField()
    score = serializers.DecimalField(max_digits=5, decimal_places=2, allow_null=True)
    comment = serializers.CharField(max_length=255, required=False, allow_blank=True)


class ReportCardSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.user.get_full_name')
    student_matricule = serializers.ReadOnlyField(source='student.matricule')
    classroom_name = serializers.ReadOnlyField(source='classroom.name')

    class Meta:
        model = ReportCard
        fields = '__all__'


class FicheSerializer(serializers.Serializer):
    """Rattache un compte existant à une fiche élève, enseignant, ou à des enfants."""
    matricule = serializers.CharField(max_length=50, required=False)
    current_class = serializers.PrimaryKeyRelatedField(
        queryset=Classroom.objects.all(), required=False, allow_null=True
    )
    children = serializers.PrimaryKeyRelatedField(queryset=StudentProfile.objects.all(), many=True, required=False)

    def validate(self, attrs):
        compte = self.context['compte']
        if compte.role == 'PARENT':
            if 'children' not in attrs:
                raise serializers.ValidationError({'children': 'Choisissez les enfants.'})
            return attrs
        modeles = {'ELEVE': (StudentProfile, 'student_profile'), 'ENSEIGNANT': (TeacherProfile, 'teacher_profile')}
        if compte.role not in modeles:
            raise serializers.ValidationError({'detail': "Ce rôle n'a pas de fiche."})
        modele, relation = modeles[compte.role]
        if hasattr(compte, relation):
            raise serializers.ValidationError({'detail': 'Ce compte a déjà une fiche.'})
        if not attrs.get('matricule'):
            raise serializers.ValidationError({'matricule': 'Le matricule est obligatoire.'})
        if modele.objects.filter(matricule=attrs['matricule']).exists():
            raise serializers.ValidationError({'matricule': 'Ce matricule est déjà utilisé.'})
        return attrs

    @transaction.atomic
    def save(self):
        compte, data = self.context['compte'], self.validated_data
        if compte.role == 'PARENT':
            compte.children.exclude(pk__in=[e.pk for e in data['children']]).update(parent=None)
            StudentProfile.objects.filter(pk__in=[e.pk for e in data['children']]).update(parent=compte)
        elif compte.role == 'ELEVE':
            StudentProfile.objects.create(
                user=compte, matricule=data['matricule'], current_class=data.get('current_class')
            )
        else:
            TeacherProfile.objects.create(user=compte, matricule=data['matricule'])

