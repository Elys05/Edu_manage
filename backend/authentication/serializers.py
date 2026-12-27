from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Enrichit le token JWT avec les informations du profil utilisateur."""
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['username'] = user.username
        token['email'] = user.email
        token['role'] = user.role
        token['full_name'] = user.get_full_name()
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = {
            'id': self.user.id,
            'username': self.user.username,
            'email': self.user.email,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'role': self.user.role,
        }
        return data

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'address', 'avatar', 'date_of_birth',
            'is_active', 'date_joined'
        ]
        read_only_fields = ['id', 'date_joined']


class AdminUserSerializer(UserSerializer):
    """Compte vu et géré par l'administrateur."""
    password = serializers.CharField(write_only=True, required=False)
    fiche = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ['password', 'fiche']

    def get_fiche(self, user):
        """'ok', 'manquante' ou None quand le rôle n'a pas de fiche."""
        if user.role == 'ELEVE':
            return 'ok' if hasattr(user, 'student_profile') else 'manquante'
        if user.role == 'ENSEIGNANT':
            return 'ok' if hasattr(user, 'teacher_profile') else 'manquante'
        if user.role == 'PARENT':
            return 'ok' if user.children.exists() else 'manquante'
        return None

    def validate(self, attrs):
        compte = self.instance
        moi = self.context['request'].user
        role = attrs.get('role')

        if compte is None:
            if not attrs.get('password'):
                raise serializers.ValidationError({'password': 'Le mot de passe est obligatoire.'})
            try:
                validate_password(attrs['password'])
            except DjangoValidationError as erreur:
                raise serializers.ValidationError({'password': erreur.messages})
            return attrs

        attrs.pop('password', None)  # passe par reset_password
        if compte.is_superuser and not moi.is_superuser:
            raise serializers.ValidationError({'detail': 'Ce compte est protégé.'})
        change_role = role and role != compte.role
        if compte == moi and (change_role or attrs.get('is_active') is False):
            raise serializers.ValidationError(
                {'detail': 'Vous ne pouvez pas changer votre rôle ni désactiver votre propre compte.'}
            )
        if change_role and (
            hasattr(compte, 'student_profile') or hasattr(compte, 'teacher_profile') or compte.children.exists()
        ):
            raise serializers.ValidationError(
                {'role': "Ce compte a déjà une fiche ou des enfants rattachés : son rôle ne peut plus changer."}
            )
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(password=validated_data.pop('password'), **validated_data)


class ResetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        try:
            validate_password(value, self.context['user'])
        except DjangoValidationError as erreur:
            raise serializers.ValidationError(erreur.messages)
        return value


class ProfileSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        read_only_fields = ['id', 'username', 'role', 'is_active', 'date_joined']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'password', 'password_confirm', 'phone', 'address'
        ]

    def validate(self, attrs):
        if attrs.get('password') != attrs.get('password_confirm'):
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        compte = User(**{k: v for k, v in attrs.items() if k not in ('password', 'password_confirm')})
        try:
            validate_password(attrs['password'], compte)
        except DjangoValidationError as erreur:
            raise serializers.ValidationError({'password': erreur.messages})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        return user


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError("L'ancien mot de passe est incorrect.")
        return value

    def validate_new_password(self, value):
        try:
            validate_password(value, self.context['request'].user)
        except DjangoValidationError as erreur:
            raise serializers.ValidationError(erreur.messages)
        return value
